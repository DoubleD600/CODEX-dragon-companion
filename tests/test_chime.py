"""Local cue tests. Decode in memory without playing through the user's device."""
from array import array
import io
import sys
import unittest
import wave

from dragon_companion import chime


class CueTests(unittest.TestCase):
    def test_pcm_phrases(self):
        distinct=set()
        for name in chime.PHRASES:
            payload=chime.tone(name)
            self.assertIs(payload,chime.tone(name))
            with wave.open(io.BytesIO(payload)) as wav:
                self.assertEqual((wav.getnchannels(),wav.getframerate(),wav.getsampwidth()),(1,22050,2))
                self.assertTrue(.10 < wav.getnframes()/wav.getframerate() < .5)
                signal=array("h",wav.readframes(wav.getnframes()))
            if sys.byteorder=="big":
                signal.byteswap()
            self.assertEqual((signal[0],signal[-1]),(0,0))
            self.assertTrue(1800<max(map(abs,signal))<7000)
            self.assertLess(abs(sum(signal)/len(signal)),2)
            distinct.add(payload)
        self.assertEqual(len(distinct),len(chime.PHRASES))

    def test_only_curated_event_keys_are_cached(self):
        self.assertIs(chime.tone("rub"),chime.tone("pat"))
        self.assertIs(chime.tone("lap"),chime.tone("done"))
        self.assertIs(chime.tone("unknown"),chime.tone("boop"))
        self.assertNotEqual(chime.tone("turn"),chime.tone("reverse"))
