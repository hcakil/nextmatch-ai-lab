from chat.store import SessionStore


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_a_new_id_creates_a_session_and_the_same_id_returns_it():
    store = SessionStore()
    first = store.get("session-one")
    assert store.get("session-one") is first
    assert store.get("session-two") is not first
    assert len(store) == 2


def test_each_session_has_its_own_lock():
    store = SessionStore()
    assert store.get("session-one").lock is not store.get("session-two").lock
    assert store.get("session-one").lock is store.get("session-one").lock


def test_a_full_store_drops_the_session_used_longest_ago():
    store = SessionStore(max_sessions=2)
    one = store.get("session-one")
    store.get("session-two")
    store.get("session-one")  # used again, so session-two is now the oldest
    store.get("session-three")
    assert len(store) == 2
    assert store.get("session-one") is one
    assert store.get("session-two").turns == 0  # a fresh session, the old one was dropped


def test_a_session_idle_for_an_hour_is_dropped():
    clock = Clock()
    store = SessionStore(clock=clock)
    old = store.get("session-one")
    old.turns = 5
    clock.now = 60 * 60
    assert store.get("session-one") is old  # exactly an hour is not over the limit
    clock.now = 60 * 60 * 2 + 1
    fresh = store.get("session-one")
    assert fresh is not old
    assert fresh.turns == 0


def test_use_keeps_a_session_alive():
    clock = Clock()
    store = SessionStore(clock=clock, idle_seconds=100)
    kept = store.get("session-one")
    for now in (60, 120, 180):
        clock.now = now
        assert store.get("session-one") is kept


def test_idle_sessions_leave_the_store_when_another_is_used():
    clock = Clock()
    store = SessionStore(clock=clock, idle_seconds=100)
    store.get("session-one")
    clock.now = 500
    store.get("session-two")
    assert len(store) == 1
