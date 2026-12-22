import unittest
from unittest.mock import patch, call
import drag_worker as drag
from settings_store import DEFAULTS

class FakeStop:
    def __init__(self, limit):
        self.steps = 0
        self.limit = limit
    def is_set(self):
        return self.steps >= self.limit
    def wait(self, delay):
        self.steps += 1

class WorkerTests(unittest.TestCase):
    def simulate(self, states, delay):
        settings = DEFAULTS.copy()
        settings["delay_ms"] = delay
        worker = drag.DragWorker(settings)
        clock = FakeStop(len(states))
        worker.stop_event = clock
        with patch.object(drag.user, "GetAsyncKeyState", side_effect=states), \
             patch.object(drag, "foreground_layout", return_value=1), \
             patch.object(drag, "key_vk", return_value=222), \
             patch.object(drag.user, "MapVirtualKeyExW", return_value=40), \
             patch.object(drag.time, "monotonic", side_effect=lambda: clock.steps * 0.01), \
             patch.object(drag, "send_scan") as send:
            worker.run()
        return worker, send.call_args_list

    def test_press_hold_release(self):
        worker, calls = self.simulate([0, 0x8000, 0x8000, 0], 0)
        self.assertEqual(calls, [call(40, True), call(40, False)])
        self.assertEqual(worker.sent_count, 1)

    def test_wait_then_select(self):
        worker, calls = self.simulate([0x8000, 0x8000, 0x8000, 0], 12)
        self.assertEqual(calls, [call(40, True), call(40, False)])
        self.assertEqual(worker.sent_count, 1)

    def test_release_before_delay(self):
        worker, calls = self.simulate([0x8000, 0, 0x8000, 0], 12)
        self.assertEqual(calls, [])
        self.assertEqual(worker.sent_count, 0)

if __name__ == "__main__":
    unittest.main()
