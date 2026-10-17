import dis
import sys
import unittest
from tools.build_exe import fix_old_disassembler


class BuildCompatibilityTests(unittest.TestCase):
    @unittest.skipUnless(sys.version_info[:3] in ((3, 10, 0), (3, 10, 1)), 'Only affected CPython versions')
    def test_extended_argument_is_reset_at_no_argument_opcode(self):
        original = dis._unpack_opargs
        try:
            fix_old_disassembler()
            code = bytes([dis.EXTENDED_ARG, 1, dis.opmap['NOP'], 0,
                          dis.EXTENDED_ARG, 1, dis.opmap['LOAD_CONST'], 0])
            self.assertEqual(list(dis._unpack_opargs(code))[-1][2], 256)
        finally:
            dis._unpack_opargs = original
