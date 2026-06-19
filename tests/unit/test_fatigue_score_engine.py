import unittest

from vision.fatigue_score_engine import FatigueScoreEngine


class FatigueScoreEngineTest(unittest.TestCase):
    def test_initial_state_is_normal(self):
        engine = FatigueScoreEngine()

        self.assertEqual(engine.score, 0.0)
        self.assertEqual(engine.level, "NORMAL")

    def test_yawn_adds_score_and_emits_event_once_during_cooldown(self):
        engine = FatigueScoreEngine()

        events = engine.update(
            yawn=True,
            eyes_closed=False,
            closed_frames=0,
            nod=False,
            co2_level="NORMAL",
            mouth_open=True,
        )
        repeated_events = engine.update(
            yawn=True,
            eyes_closed=False,
            closed_frames=0,
            nod=False,
            co2_level="NORMAL",
            mouth_open=True,
        )

        self.assertEqual(events, ["YAWN"])
        self.assertEqual(repeated_events, [])
        self.assertEqual(engine.score, 5.0)

    def test_co2_level_multiplies_visual_signal_score(self):
        engine = FatigueScoreEngine()

        events = engine.update(
            yawn=True,
            eyes_closed=False,
            closed_frames=0,
            nod=False,
            co2_level="CRITICO",
            mouth_open=True,
        )

        self.assertEqual(events, ["YAWN"])
        self.assertEqual(engine.score, 7.5)

    def test_asleep_start_and_end_events(self):
        engine = FatigueScoreEngine()

        start_events = engine.update(
            yawn=False,
            eyes_closed=True,
            closed_frames=FatigueScoreEngine.ASLEEP_FRAMES_THRESHOLD,
            nod=False,
        )
        end_events = engine.update(
            yawn=False,
            eyes_closed=False,
            closed_frames=0,
            nod=False,
        )

        self.assertEqual(start_events, ["ASLEEP_START"])
        self.assertEqual(end_events, ["ASLEEP_END"])

    def test_level_thresholds(self):
        engine = FatigueScoreEngine()

        cases = [
            (0, "NORMAL"),
            (30, "ATENCION"),
            (55, "RIESGO"),
            (75, "SEVERO"),
            (90, "CRITICO"),
        ]

        for score, expected_level in cases:
            with self.subTest(score=score):
                engine.score = score
                self.assertEqual(engine.level, expected_level)


if __name__ == "__main__":
    unittest.main()
