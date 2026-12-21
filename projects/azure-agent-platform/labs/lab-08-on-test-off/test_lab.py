LAB_MODULE = "ontestoff"


class FakeApp:
    """Pretends to be Azure. Records every scale call."""

    def __init__(self, fail_down=0, fail_up=False):
        self.replicas, self.calls, self.fail_down, self.fail_up = 0, [], fail_down, fail_up

    def scale(self, n):
        self.calls.append(n)
        if n == 1 and self.fail_up:
            raise RuntimeError("azure error")
        if n == 0 and self.fail_down > 0:
            self.fail_down -= 1
            raise RuntimeError("busy")
        self.replicas = n


def test_passed(lab):
    app = FakeApp()
    r = lab.on_test_off(app.scale, lambda: True, lambda: 0)
    assert (r.status, r.exit_code, r.scaled_back, app.replicas, app.calls) == ("passed", 0, True, 0, [1, 0])


def test_failed_is_still_turned_off(lab):
    app = FakeApp()
    assert lab.on_test_off(app.scale, lambda: True, lambda: 2).status == "failed" and app.replicas == 0


def test_crash_is_still_turned_off(lab):
    app = FakeApp()

    def crash():
        raise RuntimeError("test crashed")

    assert lab.on_test_off(app.scale, lambda: True, crash).status == "error" and app.replicas == 0


def test_not_ready_does_not_run_the_test(lab):
    app, ran = FakeApp(), []
    r = lab.on_test_off(app.scale, lambda: False, lambda: ran.append(1) or 0)
    assert r.status == "not-ready" and ran == [] and app.replicas == 0


def test_scale_up_error(lab):
    app = FakeApp(fail_up=True)
    r = lab.on_test_off(app.scale, lambda: True, lambda: 0)
    assert r.status == "error" and app.calls[-1] == 0 and r.scaled_back


def test_scale_back_retries(lab):
    assert lab.scale_back(FakeApp(fail_down=2).scale) is True
    app = FakeApp(fail_down=99)
    assert lab.scale_back(app.scale) is False and app.calls == [0, 0, 0]
