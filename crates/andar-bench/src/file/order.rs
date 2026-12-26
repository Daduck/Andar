//! Counterfactual serial order replays plus an exact lookup/publication replay.
use super::*;
use andar_core::{
    cache::Cache,
    reader::{Observation, Timeline},
};
use std::{collections::HashMap, io::BufWriter};

pub(super) struct Record {
    event: Event,
    dispatch: u64,
    op: Observation,
    done: u64,
    access: Access,
}

pub(super) fn observe(
    engine: &Engine,
    event: Event,
    clock: &Timeline,
    log: &mut Vec<Record>,
) -> io::Result<(Page, Access)> {
    let dispatch = clock.tick();
    let mut op = Observation::default();
    let result = match engine {
        Engine::Cached(reader) => reader.read_observed(event.key, clock, &mut op),
        Engine::Direct(file) => {
            let value = file.read(event.key);
            op.io_done = clock.tick();
            value.map(|page| (page, Access::Source))
        }
    }?;
    log.push(Record {
        event,
        dispatch,
        op,
        done: clock.tick(),
        access: result.1,
    });
    Ok(result)
}

fn replay(
    rows: &[Record],
    policy: Policy,
    slots: usize,
    warm: u32,
    order: fn(&Record) -> u64,
    exact: bool,
) -> io::Result<Value> {
    let mut cache = Cache::<()>::new(policy, slots);
    let mut steps = Vec::with_capacity(rows.len() * 2);
    for r in rows {
        steps.push((order(r), r, false));
        if exact && r.op.publish != 0 {
            steps.push((r.op.publish, r, true));
        }
    }
    steps.sort_unstable_by_key(|step| step.0);
    let (mut reads, mut a_misses, mut admissions, mut resets, mut followers) = (0u64, 0, 0, 0, 0);
    let mut last = None;
    let mut leaders = HashMap::new();
    for (_, r, fill) in steps {
        let key = r.event.key;
        if fill {
            if cache.fill(key, (), r.op.admit) != r.op.filled {
                return Err(Error::other("fill replay mismatch"));
            }
            continue;
        }
        let (hit, admit) = cache.lookup(key);
        let hit = hit.is_some();
        let follower = exact && r.access == Access::Shared;
        if exact {
            if hit != (r.access == Access::Hit) || admit != r.op.admit || r.op.failed {
                return Err(Error::other("lookup replay mismatch"));
            }
            if r.access == Access::Source {
                if r.op.flight != r.op.lookup
                    || r.op.io_done <= r.op.lookup
                    || r.op.publish <= r.op.io_done
                {
                    return Err(Error::other("invalid source order"));
                }
                leaders.insert(r.op.flight, (key, r.op.publish));
            } else if follower
                && !matches!(leaders.get(&r.op.flight),Some(&(k,end)) if k==key && end<r.done)
            {
                return Err(Error::other("invalid shared read"));
            }
        } else if !hit {
            cache.fill(key, (), admit);
        }
        if r.event.seq < warm {
            continue;
        }
        if !hit {
            a_misses += u32::from(key.dataset == 1);
            reads += u64::from(!follower);
            followers += u32::from(follower);
        }
        if key.dataset == 2 {
            if policy == Policy::ScanResistant && last.is_some_and(|b: u32| b + 1 != key.block) {
                resets += 1;
            }
            last = Some(key.block);
            admissions += u32::from(admit && !hit && !follower);
        }
    }
    Ok(
        json!({"reads":reads,"file_bytes":reads*(PAGE+8) as u64,"a_misses":a_misses,
              "scan_admissions":admissions,"scan_resets":resets,"followers":followers}),
    )
}

pub(super) fn analyze(
    path: &Path,
    mut rows: Vec<Record>,
    name: &str,
    slots: usize,
    warm: u32,
    row: &Value,
) -> io::Result<Value> {
    rows.sort_unstable_by_key(|r| r.event.seq);
    let mut out = BufWriter::new(fs::File::create_new(path)?);
    writeln!(
        out,
        "seq,dataset,relation,block,dispatch,lookup,flight,io_done,publish,done,access,admit,filled,wait_ns,held_ns,sleep_ns,wakes,copies"
    )?;
    let mut totals = [0u64; 5];
    for (index, r) in rows.iter().enumerate() {
        let op = &r.op;
        let key = r.event.key;
        if index != r.event.seq as usize || r.done <= r.dispatch {
            return Err(Error::other("invalid observation sequence"));
        }
        writeln!(
            out,
            "{},{},{},{},{},{},{},{},{},{},{:?},{},{},{},{},{},{},{}",
            index,
            key.dataset,
            key.relation,
            key.block,
            r.dispatch,
            op.lookup,
            op.flight,
            op.io_done,
            op.publish,
            r.done,
            r.access,
            op.admit,
            op.filled,
            op.wait_ns,
            op.held_ns,
            op.sleep_ns,
            op.wakes,
            op.copies
        )?;
        if r.event.seq >= warm {
            for (counter, n) in totals.iter_mut().zip([
                op.wait_ns,
                op.held_ns,
                op.sleep_ns,
                op.wakes.into(),
                op.copies.into(),
            ]) {
                *counter += n;
            }
        }
    }
    out.flush()?;
    let [wait, held, sleep, wakes, copies] = totals;
    let mut stats =
        json!({"wait_ns":wait,"held_ns":held,"sleep_ns":sleep,"wakes":wakes,"page_copies":copies});
    if let Some(policy) = Policy::ALL.into_iter().find(|p| p.name() == name) {
        stats["original"] = replay(&rows, policy, slots, warm, |r| r.event.seq.into(), false)?;
        stats["dispatch"] = replay(&rows, policy, slots, warm, |r| r.dispatch, false)?;
        stats["lookup"] = replay(&rows, policy, slots, warm, |r| r.op.lookup, false)?;
        stats["actual"] = replay(&rows, policy, slots, warm, |r| r.op.lookup, true)?;
        if stats["actual"]["reads"] != row["all"]["file_reads"]
            || stats["actual"]["followers"] != row["all"]["shared"]
        {
            return Err(Error::other("observations differ from read counters"));
        }
    }
    Ok(stats)
}
