import json,unittest
from pathlib import Path
from peripheral_interfaces.pinmux import solve
class Pinmux(unittest.TestCase):
    def sample(self):return json.loads((Path(__file__).resolve().parents[1]/'examples/peripheral_v36/pinmux.json').read_text(encoding='utf-8'))
    def test_candidate(self):self.assertEqual(solve(self.sample())['assignment'],{'I2C_SCL':'2','I2C_SDA':'1','UART_TX':'3'})
    def test_reserved(self):p=self.sample();p['reserved']=['3'];self.assertEqual(solve(p)['status'],'NO_ASSIGNMENT_IN_DECLARED_MODEL')
    def test_budget(self):self.assertEqual(solve(self.sample(),1)['status'],'SEARCH_LIMIT')
    def test_unknown_pin(self):p=self.sample();p['requests'][0]['allowed_pins']=['99'];self.assertRaises(ValueError,solve,p)
    def test_duplicate(self):p=self.sample();p['requests'].append(p['requests'][0]);self.assertRaises(ValueError,solve,p)
