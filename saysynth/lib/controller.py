"""
utilities for registering processes so they can be dynamically stopped.
"""
import os
import signal

from pathlib import Path

# where to log pids of of sequences
# these will take the form of
# ~/.saysynth/pid/{seq}.{track}.{pid}
SEQUENCE_PID_LOG = os.path.expanduser("~/.saysynth/pid")


def _read_pid_file(path):
    with open(path, "r") as f:
        return list([int(l.strip()) for l in f.readlines()])


def _append_pid_file(path, pid):
    with open(path, "a") as f:
        f.write(str(pid) + "\n")


def _write_pid_file(path, pids):
    with open(path, "w") as f:
        f.write("\n".join([str(p) for p in pids]))


def ensure_pid_log():
    if not os.path.exists(SEQUENCE_PID_LOG):
        os.makedirs(SEQUENCE_PID_LOG)


def _list_pid_file_paths(seq=None, track=None, ad=None, pid=None):
    """
    list pid file paths by seq, track, and/or pid
    """
    return Path(SEQUENCE_PID_LOG).glob(
        f'{seq or "*"}.{track or "*"}.{ad or "*"}.{pid or "*"}'
    )


def add_parent_pid(seq, track, ad, pid):
    """
    Associate a pid with a track wihin a sequence.
    """
    Path(f"{SEQUENCE_PID_LOG}/{seq}.{track}.{ad}.{pid}").touch()


def rm_parent_pid(seq=None, track=None, ad=None):
    """
    Remove pid log files for a seq and/or track
    """
    for path in _list_pid_file_paths(seq=seq, track=track, ad=ad):
        path.unlink()


def add_child_pid(child_pid, parent_pid):
    """
    add a child pid to a parent_pid
    """
    paths = _list_pid_file_paths(pid=parent_pid)
    for path in paths:
        _append_pid_file(path, child_pid)


def rm_child_pid(child_pid, parent_pid):
    """
    remove a child pid from a parent_pid
    """
    paths = _list_pid_file_paths(pid=parent_pid)
    for path in paths:
        pids = set(_read_pid_file(path))
        pids.remove(child_pid)
        _write_pid_file(path, pids)


def lookup_parent_pids(seq=None, track=None, ad=None):
    """
    Lookup all of the parent pids for a seq and/or track
    """
    return [
        int(str(path).split(".")[-1]) for path in _list_pid_file_paths(seq, track, ad)
    ]


def lookup_child_pids(seq=None, track=None, ad=None):
    """
    Lookup the child pids for a seq and/or track
    """
    pids = []
    for path in _list_pid_file_paths(seq, track, ad):
        pids.extend(_read_pid_file(path))
    return list(set(pids))


def lookup_pids(seq=None, track=None, ad=None):
    """
    Lookup all pids for a sequence / track
    """
    return lookup_parent_pids(seq, track, ad) + lookup_child_pids(seq, track, ad)


def stop_child_pids(seq=None, track=None, ad=None):
    pids = lookup_child_pids(seq, track, ad)
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            # remove the pid log file
            for path in _list_pid_file_paths(pid=pid):
                path.unlink()
    rm_parent_pid(seq, track, ad)
