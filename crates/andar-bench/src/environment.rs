use serde_json::{Value, json};
use std::{env::consts, io, path::Path, process::Command};

pub fn identity() -> io::Result<Value> {
    let py = if cfg!(windows) { "python" } else { "python3" };
    let digest = Command::new(py)
        .args([
            "-I",
            "-c",
            "import sys,hashlib; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())",
        ])
        .arg(std::env::current_exe()?)
        .output()?;
    if !digest.status.success() {
        return Err(io::Error::other("cannot identify benchmark binary"));
    }
    Ok(json!({"os":consts::OS,"arch":consts::ARCH,
        "commit":env!("ANDAR_COMMIT"),"dirty":env!("ANDAR_DIRTY")=="true",
        "rustc":env!("ANDAR_RUSTC"),"lock":include_str!("../../../Cargo.lock"),
        "target":env!("ANDAR_TARGET"),"profile":env!("ANDAR_PROFILE"),
        "opt":env!("ANDAR_OPT_LEVEL"),
        "binary_sha256":String::from_utf8_lossy(&digest.stdout).trim()}))
}

pub fn saved(dir: &Path, limit: u64) -> io::Result<Value> {
    let bytes = std::fs::read(dir.join("run.json"))?;
    let run: Value = serde_json::from_slice(&bytes)?;
    let mut expected = identity()?;
    let host = &run["environment"]["host"];
    let job = &run["environment"]["job"];
    expected["file_limit_bytes"] = json!(limit);
    expected["host"] = host.clone();
    expected["job"] = json!(std::env::var("ANDAR_JOB").ok());
    if run["environment"] != expected
        || (!job.is_null() && !job.is_string())
        || host["free_bytes"].as_u64().is_none_or(|n| n < limit)
        || !host["release"].is_string()
        || host.as_object().is_none_or(|h| h.len() != 6)
        || !["filesystem", "storage", "virtualization"]
            .iter()
            .all(|k| host.get(k).is_some_and(|v| v.is_null() || v.is_string()))
        || !host
            .get("ram_bytes")
            .is_some_and(|v| v.is_null() || v.as_u64().is_some_and(|n| n > 0))
        || serde_json::to_vec_pretty(&run)? != bytes
    {
        return Err(io::Error::other(
            "invalid environment or different evaluator",
        ));
    }
    Ok(run)
}

pub fn prepare(dir: &Path, limit: u64) -> io::Result<Value> {
    if let Some(parent) = dir.parent() {
        std::fs::create_dir_all(parent)?;
    }
    std::fs::create_dir(dir)?;
    let py = if cfg!(windows) { "python" } else { "python3" };
    let code = r#"import json,shutil,sys,os,platform,subprocess
data=dict(free_bytes=shutil.disk_usage('.').free,release=platform.release(),
          ram_bytes=None,filesystem=None,storage=None,virtualization=None)
if sys.platform=='win32':
    import ctypes
    m=(ctypes.c_ulonglong*8)(64)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(m): data['ram_bytes']=m[1]
    fs=ctypes.create_unicode_buffer(256)
    if ctypes.windll.kernel32.GetVolumeInformationW(None,None,0,None,None,None,fs,256): data['filesystem']=fs.value
else:
    try:
        if sys.platform=='darwin':
            data['ram_bytes']=int(subprocess.check_output(['/usr/sbin/sysctl','-n','hw.memsize']))
        else:
            data['ram_bytes']=os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')
        if sys.platform.startswith('linux'):
            data['filesystem']=subprocess.check_output(['stat','-f','-c','%T','.'],text=True).strip()
            if 'microsoft' in platform.release().lower(): data['virtualization']='WSL'
    except (ValueError,OSError,subprocess.SubprocessError): pass
print(json.dumps(data))"#;
    let probe = Command::new(py)
        .args(["-I", "-c", code])
        .current_dir(dir)
        .output()
        .map_err(|_| io::Error::other("Python 3 required for disk preflight"))?;
    let host: Value = serde_json::from_slice(&probe.stdout)?;
    if host["free_bytes"].as_u64().unwrap_or(0) < limit {
        return Err(io::Error::other(format!(
            "need at least {limit} free bytes"
        )));
    }
    let mut env = identity()?;
    env["host"] = host;
    env["file_limit_bytes"] = json!(limit);
    env["job"] = json!(std::env::var("ANDAR_JOB").ok());
    Ok(env)
}
