# -*- coding: utf-8 -*-
"""Unit tests for harmonize_baseline.py (stdlib unittest)."""
import unittest

from harmonize_baseline import HarmonizeBaseline, load_tsv, parse_atime, parse_gdpl, parse_table_text


ATIME_STR = "[202401011000]"
ATIME_TS = parse_atime(ATIME_STR)
ORIG_2D = 1602302
FIX_2D = 1602480
ORIG_SP = "/Game/UI/Old.Old"
FIX_SP = "/Game/UI/Old_a.Old_a"


def sample_tables():
    return {
        "amend_2D": {ORIG_2D: {"target": FIX_2D, "tbGDPL": [1, 6, 2, 1]}},
        "amend_Spine": {ORIG_SP: {"target": FIX_SP, "tbGDPL": [7, 5, 2, 3]}},
        "amend_Sequence": {"/Game/Seq/S.S": {"target": "/Game/Seq/S_a.S_a", "tbGDPL": None}},
        "amend_3D": {"/Game/Body/B.B": {"target": None, "tbGDPL": [7, 5, 2, 3]}},
        "amend_Audio": {3182: {"target": 3183, "tbGDPL": None}},
        "amend_CGSpine": {"/Game/CG/C.C": {"target": "/Game/CG/C_a.C_a", "tbGDPL": [7, 5, 2, 3]}},
    }


def engine_with_time(cfg=None, atime=ATIME_STR, possession_mode=None):
    c = dict(cfg or {})
    if possession_mode:
        c["possession_mode"] = possession_mode
    # Default fixture mode uses explicit get-time simulation unless caller overrides possession_mode.
    c.setdefault("possession_mode", "owned_get_time")
    return HarmonizeBaseline(c, sample_tables(), lambda gdpl: {"ATime": atime} if atime is not None else {"ATime": ""})


class HarmonizeBaselineTests(unittest.TestCase):
    def test_localization_1_negates_everything(self):
        e = HarmonizeBaseline({"localization": 1, "bOpenAmend": True}, sample_tables())
        self.assertTrue(e.b_negated)
        self.assertFalse(e.is_fix())
        self.assertEqual(e.amend_image_id(ORIG_2D), ORIG_2D)
        self.assertEqual(e.amend_spine_path(ORIG_SP), ORIG_SP)
        self.assertEqual(e.amend_sequence_path("/Game/Seq/S.S"), "/Game/Seq/S.S")
        self.assertEqual(e.amend_cg_spine_path("/Game/CG/C.C"), "/Game/CG/C.C")
        self.assertEqual(e.amend_movie_path(ORIG_SP), ORIG_SP)
        self.assertEqual(e.amend_audio_id(3182), 3182)
        self.assertFalse(e.is_fix_3d_flag("/Game/Body/B.B"))
        self.assertFalse(e.is_fix_3d_flag("/Game/Body/Other.Other"))
        self.assertFalse(e.is_fix_3d_flag(""))
        for cat, key in [("amend_2D", ORIG_2D), ("amend_CGSpine", "/Game/CG/C.C")]:
            _, applied, reason = e.resolve(cat, key)
            self.assertFalse(applied)
            self.assertIn("switch_off_or_localization_negated", reason)

    def test_b_open_amend_false_closes_all(self):
        e = HarmonizeBaseline({"localization": 0, "bOpenAmend": False, "SKIN_AMEND_SWITCH": 0}, sample_tables())
        self.assertFalse(e.is_fix())
        self.assertEqual(e.amend_image_id(ORIG_2D), ORIG_2D)
        self.assertEqual(e.amend_spine_path(ORIG_SP), ORIG_SP)
        self.assertEqual(e.amend_cg_spine_path("/Game/CG/C.C"), "/Game/CG/C.C")
        self.assertFalse(e.is_fix_3d_flag("/Game/Body/B.B"))
        self.assertFalse(e.is_fix_3d_flag("/Game/NotInTable.X"))

    def test_checktime_server_shield_short_circuits(self):
        e = engine_with_time({"bServerShield": True}, atime="[209901011000]")
        self.assertTrue(e.check_time([1, 2, 3, 4], n_get_time=1))

    def test_checktime_no_gdpl_true(self):
        e = engine_with_time()
        self.assertTrue(e.check_time(None))
        self.assertTrue(e.check_time([]))
        self.assertTrue(e.check_time([1, 2], n_get_time=1))

    def test_checktime_template_missing_true(self):
        e = HarmonizeBaseline({"possession_mode": "owned_get_time"}, sample_tables(), lambda gdpl: None)
        self.assertTrue(e.check_time([9, 9, 9, 9], n_get_time=1))

    def test_checktime_no_atime_true(self):
        for at in (None, "", "[]"):
            e = engine_with_time(atime=at)
            self.assertTrue(e.check_time([1, 6, 2, 1], n_get_time=1))

    def test_checktime_nonpositive_atime_true(self):
        for at in ("[-1]", "[0]", "0"):
            e = engine_with_time(atime=at)
            self.assertTrue(e.check_time([1, 6, 2, 1], n_get_time=1))

    def test_checktime_unowned_true(self):
        e = engine_with_time(atime="[209901011000]")
        self.assertTrue(e.check_time([1, 6, 2, 1], owned=False))

    def test_checktime_fresh_policy_true_for_valid_atime(self):
        e = HarmonizeBaseline({"possession_mode": "fresh_after_atime"}, sample_tables(),
                              lambda gdpl: {"ATime": "[209901011000]"})
        self.assertTrue(e.check_time([1, 6, 2, 1]))

    def test_checktime_ngettime_le_zero_false(self):
        e = engine_with_time()
        for ng in (0, -1, -99):
            ok, reason, _ = e.check_time_detail([1, 6, 2, 1], n_get_time=ng)
            self.assertFalse(ok)
            self.assertIn("nGetTime<=0", reason)

    def test_checktime_equal_atime_strictly_false(self):
        e = engine_with_time()
        ok, reason, _ = e.check_time_detail([1, 6, 2, 1], n_get_time=ATIME_TS)
        self.assertFalse(ok, "Lua uses strict nGetTime > nATime, equality must be False")
        self.assertIn("nGetTime==nATime", reason)

    def test_checktime_greater_atime_true_and_less_false(self):
        e = engine_with_time()
        self.assertTrue(e.check_time([1, 6, 2, 1], n_get_time=ATIME_TS + 1))
        self.assertFalse(e.check_time([1, 6, 2, 1], n_get_time=ATIME_TS - 1))

    def test_cgspine_skips_checktime_even_with_gdpl(self):
        class NoCheckEngine(HarmonizeBaseline):
            def check_time_detail(self, *a, **kw):
                raise AssertionError("CGSpine must not call CheckTime")
            def check_time(self, *a, **kw):
                raise AssertionError("CGSpine must not call CheckTime")
        e = NoCheckEngine({"possession_mode": "fresh_after_atime"}, sample_tables())
        self.assertEqual(e.amend_cg_spine_path("/Game/CG/C.C"), "/Game/CG/C_a.C_a")

    def test_is_fix_3d_outside_table_true_not_path(self):
        e = HarmonizeBaseline()
        out = e.is_fix_3d_flag("/Game/Characters/Girl/unlisted_body_skm.unlisted_body_skm")
        self.assertIs(type(out), bool)
        self.assertTrue(out)
        self.assertNotIsInstance(out, str)

    def test_is_fix_3d_listed_uses_checktime_and_3d_resolve_keeps_path(self):
        # Listed path + valid ATime + old acquisition => flag False, path still original.
        e = engine_with_time(atime="[202501011000]")
        e.tables["amend_3D"]["/Game/Body/B.B"]["tbGDPL"] = [7, 5, 2, 3]
        e.config["n_get_time"] = ATIME_TS  # 2024, before 2025 ATime
        self.assertFalse(e.is_fix_3d_flag("/Game/Body/B.B"))
        val, applied, reason = e.resolve("amend_3D", "/Game/Body/B.B")
        self.assertEqual(val, "/Game/Body/B.B")
        self.assertFalse(applied)
        self.assertIn("3D_no_path_replacement", reason)
        self.assertTrue(e.is_fix_3d_flag(""))

    def test_amend_3d_has_10_rows_in_real_pack(self):
        # Independent of caller cwd: derive G drive fixed fixture through module path-free CLI default.
        from pathlib import Path
        root = Path(r"G:\cbjq_recon\ue5_rebuild_resource_pack\client_pak\Settings\resource\resource_amend\amend_3D.txt")
        if root.is_file():
            hdr, rows, kind = load_tsv(root)
            self.assertEqual(hdr, ["GDPL", "Original_Path"])
            self.assertEqual(kind, "tsv_hash_header")
            self.assertEqual(len(rows), 10)
            self.assertTrue(all(r["GDPL"].startswith("{") for r in rows))

    def test_path_miss_and_none_input_unchanged(self):
        e = HarmonizeBaseline()
        self.assertEqual(e.amend_image_id(999999999), 999999999)
        self.assertEqual(e.amend_spine_path("/Game/No/Such.Such"), "/Game/No/Such.Such")
        self.assertIsNone(e.amend_image_id(None))
        self.assertIsNone(e.amend_spine_path(None))

    def test_movie_reuses_spine_table(self):
        e = HarmonizeBaseline({"possession_mode": "unowned"}, sample_tables())
        self.assertEqual(e.amend_movie_path(ORIG_SP), FIX_SP)
        # And must miss a key present only in an independent hypothetical movie table.
        e.tables["amend_Movie"] = {"M": {"target": "M_a"}}
        self.assertEqual(e.amend_movie_path("M"), "M")

    def test_audio_none_target_falls_back(self):
        t = sample_tables()
        t["amend_Audio"][3182]["target"] = None
        e = HarmonizeBaseline({"possession_mode": "unowned"}, t)
        self.assertEqual(e.amend_audio_id(3182), 3182)

    def test_tsv_parser_header_hash_and_json_lua_fields(self):
        text = 'xxx_123\tA\tA\tA\nGDPL\tOriginal_Path\tMeta\n{1,6,2,1}\t1602302\t{"a":[1,2],"t":"x,y"}\n\t2\t\n'
        hdr, rows, kind = parse_table_text(text)
        self.assertEqual(hdr, ["GDPL", "Original_Path", "Meta"])
        self.assertEqual(kind, "tsv_hash_header")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["Meta"], '{"a":[1,2],"t":"x,y"}')
        self.assertEqual(rows[1]["GDPL"], "")
        self.assertIsNone(parse_gdpl(rows[1]["GDPL"]))
        self.assertEqual(parse_gdpl(rows[0]["GDPL"]), [1, 6, 2, 1])

    def test_control_disabled_engine_verifiable(self):
        off = HarmonizeBaseline({"bOpenAmend": False}, sample_tables())
        val, applied, _ = off.resolve("amend_2D", ORIG_2D)
        self.assertEqual(val, ORIG_2D)
        self.assertFalse(applied)


if __name__ == "__main__":
    unittest.main(verbosity=2)
