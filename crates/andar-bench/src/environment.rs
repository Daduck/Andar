use serde_json::{Value, json};
use std::{env::consts, io, path::Path, process::Command};

fn output(program: &str, args: &[&str]) -> Option<String> {
    let out = Command::new(program).args(args).output().ok()?;
    out.status
        .success()
        .then(|| String::from_utf8_lossy(&out.stdout).trim().to_owned())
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
    Ok(
        json!({"os":consts::OS,"arch":consts::ARCH,"host":host,"file_limit_bytes":limit,
      "commit":output("git",&["rev-parse","HEAD"]),"dirty":output("git",&["status","--porcelain"]).map(|s|!s.is_empty()),
      "rustc":output("rustc",&["-V"]),"lock":include_str!("../../../Cargo.lock")}),
    )
}
