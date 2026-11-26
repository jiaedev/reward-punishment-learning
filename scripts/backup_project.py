"""Create/verify an external research snapshot without moving or replacing files."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PureWindowsPath
import shutil
import subprocess

ROOT=Path(__file__).resolve().parent.parent
GROUPS=("01-eeg-derivatives","02-modeling-results","03-project-snapshot")


def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda:stream.read(8*1024*1024),b""):h.update(chunk)
    return h.hexdigest()


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT).decode("utf-8")


def data_root(project):
    path=Path(json.loads((project/"config.local.json").read_text(encoding="utf-8"))["data_root"])
    return path if path.is_absolute() else project/path


def resolve_entry(entry,manifest,project,external):
    if entry.get("external"):
        rel=entry["dataset_path"];base=external
    else:
        rel=entry["project_path"];base=project
    target=(base/rel).resolve()
    if not target.is_relative_to(base.resolve()):raise ValueError("Unsafe manifest path")
    return target


def check_historical(stats,project,manifest_path=None):
    """Keep native stat checks; opt-in restoration uses independently recorded hashes."""
    project=Path(project)
    if manifest_path is None:
        assert all([Path(p).stat().st_size,Path(p).stat().st_mtime_ns]==v for p,v in stats.items())
        return
    manifest=json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    index={str(PureWindowsPath(e["original_absolute_path"])).casefold():e
           for e in manifest["files"]+manifest["external_inputs"]}
    external=data_root(project)
    for old,expected in stats.items():
        key=str(PureWindowsPath(old)).casefold()
        if key not in index:raise ValueError("Missing content reference for "+old)
        entry=index[key]
        target=resolve_entry(entry,manifest,project,external)
        assert target.stat().st_size==expected[0]==entry["size"],target
        assert sha(target)==entry["sha256"],target


def eeg_derivative_files(project):
    '''Collect existing participant derivatives with project-relative paths intact.'''
    cache_directories = {".venv", ".cache", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
    temporary_suffixes = {".pyc", ".pyo", ".tmp", ".temp"}

    return sorted(
        path
        for participant in (project / "data/derivatives").glob("sub-*")
        if participant.is_dir()
        for path in participant.rglob("*")
        if path.is_file()
        and cache_directories.isdisjoint(path.relative_to(participant).parts[:-1])
        and path.suffix.lower() not in temporary_suffixes
    )


def create(destination):
    destination=destination.resolve()
    if destination.is_relative_to(ROOT):raise ValueError("Backup must be outside repository")
    if destination.exists():raise FileExistsError(destination)
    groups={g:[] for g in GROUPS}
    groups[GROUPS[0]]=eeg_derivative_files(ROOT)
    groups[GROUPS[1]]=[p for folder in (ROOT/"results").glob("stage6-*") for p in folder.rglob("*") if p.is_file()]
    existing=set(groups[GROUPS[0]]+groups[GROUPS[1]])
    candidates=git("ls-files","-z").split("\0")+git("ls-files","--others","--exclude-standard","-z").split("\0")
    groups[GROUPS[2]]=sorted({ROOT/p for p in candidates if p and (ROOT/p).is_file()}-existing)
    public_sources={ROOT/p for p in candidates if p}
    sources=[p for entries in groups.values() for p in entries]
    required=sum(p.stat().st_size for p in sources)
    anchor=destination.parent
    while not anchor.exists():anchor=anchor.parent
    free=shutil.disk_usage(anchor).free
    if free<required+256*1024*1024:raise OSError(f"Insufficient space: need {required}, free {free}")
    print(f"Space check passed: payload {required} bytes; free {free}",flush=True)
    destination.mkdir(parents=True,exist_ok=False)
    external=data_root(ROOT)
    entries=[]
    for group,paths in groups.items():
        for source in paths:
            rel=source.relative_to(ROOT).as_posix()
            target=destination/group/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            before=(source.stat().st_size,source.stat().st_mtime_ns)
            h=hashlib.sha256()
            with source.open("rb") as a,target.open("xb") as b:
                for chunk in iter(lambda:a.read(8*1024*1024),b""):
                    h.update(chunk);b.write(chunk)
            shutil.copystat(source,target)
            if before!=(source.stat().st_size,source.stat().st_mtime_ns):raise RuntimeError("Source changed while copying")
            if sha(target)!=h.hexdigest():raise RuntimeError("Backup digest mismatch")
            entries.append(dict(group=group,project_path=rel,backup_path=f"{group}/{rel}",
                original_absolute_path=str(source),size=before[0],sha256=h.hexdigest(),git_visible=source in public_sources))
        print(f"{group}: {len(paths)} files copied and SHA-256 verified",flush=True)
    native=json.loads((ROOT/"data/derivatives/sub-s1/preprocessing_trial_v1/manifest.json").read_text(encoding="utf-8"))["protected_input_stats"]
    originals={Path(p) for p in native if Path(p).is_relative_to(external)}
    originals|={external/"dataset_description.json",external/"code/Data/RevEx1_behavioralData.mat"}
    inputs=[]
    for path in sorted(originals):
        inputs.append(dict(external=True,dataset_path=path.relative_to(external).as_posix(),
            original_absolute_path=str(path),size=path.stat().st_size,sha256=sha(path)))
    status=git("status","--porcelain=v1","--untracked-files=all")
    manifest=dict(schema_version=1,created_utc=datetime.now(timezone.utc).isoformat(),
        git_commit=git("rev-parse","HEAD").strip(),git_dirty=bool(status.strip()),git_status=status,
        git_commit_is_execution_proof=False,git_index_patch=git("diff","--cached","--binary"),
        git_worktree_patch=git("diff","--binary"),dataset=dict(id="ds004295",version="1.0.0",
            doi="10.18112/openneuro.ds004295.v1.0.0",url="https://openneuro.org/datasets/ds004295/versions/1.0.0"),
        original_project_root=str(ROOT),original_data_root=str(external),
        restore="Each group preserves project-relative paths; reconstruct config.local.json separately.",
        settings_seed_references=[e["project_path"] for e in entries if Path(e["project_path"]).name in
            ("manifest.json","settings.json","provenance.json","validation.json","verification.json","uv.lock")],
        group_totals={g:dict(files=sum(e["group"]==g for e in entries),
                            bytes=sum(e["size"] for e in entries if e["group"]==g)) for g in GROUPS},
        files=entries,external_inputs=inputs,verification=dict(copied_files=len(entries),
            payload_bytes=required,destination_sha256_matches=True,source_size_mtime_unchanged=True))
    with (destination/"backup_manifest.json").open("x",encoding="utf-8") as f:json.dump(manifest,f,indent=2)
    print("Manifest complete: "+str(destination/"backup_manifest.json"),flush=True)


def verify(manifest_path,project=None,external=None):
    m=json.loads(manifest_path.read_text(encoding="utf-8"))
    count=0
    for e in m["files"]:
        target=resolve_entry(e,m,project,external) if project else (manifest_path.parent/e["backup_path"]).resolve()
        if not project and not target.is_relative_to(manifest_path.parent.resolve()):raise ValueError("Unsafe backup path")
        assert target.stat().st_size==e["size"] and sha(target)==e["sha256"],target
        count+=1
    if project:
        for e in m["external_inputs"]:
            target=resolve_entry(e,m,project,external)
            assert target.stat().st_size==e["size"] and sha(target)==e["sha256"],target
    return dict(status="content_hashes_match",files=count,bytes=sum(e["size"] for e in m["files"]),
                mode="restored_project" if project else "backup_copy",manifest_sha256=sha(manifest_path))


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("create");a.add_argument("--destination",type=Path,required=True)
    a=sub.add_parser("verify");a.add_argument("--manifest",type=Path,required=True)
    a.add_argument("--project-root",type=Path);a.add_argument("--data-root",type=Path)
    a.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    if args.command=="create":create(args.destination)
    else:
        if args.report.exists():raise FileExistsError(args.report)
        external=args.data_root or (data_root(args.project_root) if args.project_root else None)
        result=verify(args.manifest.resolve(),args.project_root.resolve() if args.project_root else None,
                      external.resolve() if external else None)
        with args.report.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2)
        print(result)
if __name__=="__main__":main()
