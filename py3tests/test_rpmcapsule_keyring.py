"""Capsule installs verify rpm signatures against the host's rpm keyring.

rpm 6 checks package signatures (%_pkgverify_level, default all) against the
keyring of the transaction's root; the _RPMVSF_NOSIGNATURES vsflags do not
change that.  An install into an empty --root has no keys, so every signed
package failed with NOKEY.  The keyring of the host (/) rpmdb is used instead:
verification stays on and the trust anchor is the machine running conary.
"""
from unittest import mock

import pytest

rpm = pytest.importorskip('rpm')

from conary.local import rpmcapsule  # noqa: E402
from test_rpmcapsule_nodeps import FakeTransactionSet, _op  # noqa: E402


@pytest.fixture(autouse=True)
def _quiet_syslog(monkeypatch):
    monkeypatch.setattr(rpmcapsule.log, 'syslog', mock.MagicMock(),
                        raising=False)


class KeyringSet(FakeTransactionSet):
    def __init__(self, root, keyring=None):
        FakeTransactionSet.__init__(self, [])
        self.root = root
        self.hostKeyring = keyring
        self.keyring = None
        self.vfyLevelSet = False

    def getKeyring(self):
        return self.hostKeyring

    def setKeyring(self, keyring):
        self.keyring = keyring

    def setVfyLevel(self, level):
        self.vfyLevelSet = True


def _install(monkeypatch, tmp_path, hostRoot='/'):
    sets = {}

    def factory(root, *a):
        sets.setdefault(root, KeyringSet(
            root, 'host-keyring' if root == '/' else None))
        return sets[root]
    monkeypatch.setattr(rpm, 'TransactionSet', factory)
    _op(tmp_path).doApply({})
    return sets


def test_target_transaction_uses_the_host_keyring(tmp_path, monkeypatch):
    sets = _install(monkeypatch, tmp_path)
    ts = sets[str(tmp_path)]
    assert ts.keyring == 'host-keyring'
    # the verify level is left alone: only the keys change
    assert not ts.vfyLevelSet


def test_install_into_the_host_root_loads_the_host_keyring(monkeypatch):
    # a system updating itself (or rolling back): a set made with vsflags has
    # no keyring of its own, one made without them has the host's
    monkeypatch.setattr(rpmcapsule.util, 'mkdirChain', lambda *a: None)
    sets = []

    def factory(root, *flags):
        sets.append(KeyringSet(root, None if flags else 'host-keyring'))
        return sets[-1]
    monkeypatch.setattr(rpm, 'TransactionSet', factory)
    _op('/').doApply({})
    assert sets[0].root == '/'
    assert sets[0].keyring == 'host-keyring'
    assert not sets[0].vfyLevelSet


def test_a_set_with_vsflags_has_no_keyring():
    """What the code above works around; rpm itself is asked."""
    assert rpm.TransactionSet('/', rpm._RPMVSF_NOSIGNATURES).getKeyring() is None
    assert rpm.TransactionSet('/').getKeyring() is not None


class MacroSet(KeyringSet):
    seen = None

    def __init__(self, root):
        KeyringSet.__init__(self, root)
        # rpm reads the install filters when the transaction is created
        # (a macro set after rpm.TransactionSet() has no effect)
        if MacroSet.seen is None:
            MacroSet.seen = (rpm.expandMacro('%{_install_langs}'),
                             rpm.expandMacro('%{?_excludedocs}'))


def test_install_filters_of_the_host_do_not_apply(tmp_path, monkeypatch):
    """The host's %_install_langs (a container image sets en_US) and
    %_excludedocs would silently drop files that the capsule's trove records;
    conary verify then reports every one as missing."""
    MacroSet.seen = None
    rpm.addMacro('_install_langs', 'en_US')
    rpm.addMacro('_excludedocs', '1')
    try:
        monkeypatch.setattr(rpm, 'TransactionSet',
                            lambda root, *a: MacroSet(root))
        _op(tmp_path).doApply({})
        assert MacroSet.seen == ('all', '0')
        # and the host's settings are back afterwards
        assert rpm.expandMacro('%{_install_langs}') == 'en_US'
        assert rpm.expandMacro('%{_excludedocs}') == '1'
    finally:
        rpm.delMacro('_install_langs')
        rpm.delMacro('_excludedocs')
