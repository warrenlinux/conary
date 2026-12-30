"""A capsule install creates nothing in the root on its own.

It used to make var/lock/rpm, for rpm 4.3.3.  rpm keeps its lock beside its
database now, and the directory was in the way of a package that has /var/lock
as a link into /run.
"""
import os

from test_rpmcapsule_keyring import _install, _quiet_syslog  # noqa: F401


def test_no_lock_directory_is_made(tmp_path, monkeypatch):
    _install(monkeypatch, tmp_path)
    assert not os.path.lexists(str(tmp_path / 'var'))
