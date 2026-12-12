"""Counterexamples for audited source-specific logic corrections."""
import copy
import json
import unittest
from itertools import product
from pathlib import Path

from scripts.batch.audit_master_extractions import inspect_payload, variants
from scripts.batch.repair_master_source_review import repair
from scripts.batch.repair_audience_metadata_archive import repair as repair_metadata
from ymcore.logic import MET, NOT_MET, UNKNOWN, evaluate_tree

ROOT = Path(__file__).resolve().parents[1]


class MasterReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive = json.loads((ROOT / 'data/deepseek_extractions.json').read_text(encoding='utf8'))
        cls.rows = {int(r['scheme_id']): r for r in archive['schemes']}

    def fixed(self, sid):
        original = self.rows[sid]['primary_record']
        before = copy.deepcopy(original)
        result = repair(original)
        self.assertEqual(original, before)
        self.assertEqual(inspect_payload(result)['issues'], [])
        return result

    def test_disability_alternatives_and_personal_income(self):
        p = self.fixed(153)
        for rural, income, listed, bpl40 in product((False, True), (19999, 20000, 20001, 22375, 22376), (False, True), (False, True)):
            truth = {k: True for k in p['requirements']}
            truth.update(R4_AREA=rural, R5_AREA=not rural, R4=income <= 20000,
                         R5=income <= 22375, R6=listed, R7=bpl40)
            actual = evaluate_tree(p['logic'], {k: MET if v else NOT_MET for k,v in truth.items()})
            expected = income <= (20000 if rural else 22375) and (listed or bpl40)
            self.assertEqual(actual, MET if expected else NOT_MET)
        self.assertEqual(p['requirements']['R4']['attribute'], 'annual_income')
        self.assertEqual(p['requirements']['R5']['attribute'], 'annual_income')

    def test_age_relaxation_is_bounded_and_category_specific(self):
        p = self.fixed(175)
        for age, category in product((39,40,41,44,45,46,90), (False,True)):
            truth = {k: True for k in p['requirements']}
            truth.update(R7=age <= 40, R8=age <= 45, R8_CATEGORY=category)
            actual = evaluate_tree(p['logic'], {k: MET if v else NOT_MET for k,v in truth.items()})
            self.assertEqual(actual, MET if age <= 40 or category and age <= 45 else NOT_MET)
        self.assertFalse(p['requirements']['R11']['mandatory'])

    def test_income_exemption_and_unknowns(self):
        p = self.fixed(268)
        for income, exempt in product((False,True,None), repeat=2):
            status = {k: MET for k in p['requirements']}
            convert = lambda x: UNKNOWN if x is None else MET if x else NOT_MET
            status.update(R5=convert(income), R6=convert(exempt))
            expected = MET if True in (income,exempt) else UNKNOWN if None in (income,exempt) else NOT_MET
            self.assertEqual(evaluate_tree(p['logic'], status), expected)
        self.assertFalse(p['requirements']['R5']['negate'])

    def test_grant_amount_does_not_reject_processing_unit(self):
        p = self.fixed(381)
        for cooperative, location in product((False, True), repeat=2):
            status = {k: NOT_MET for k in p['requirements']}
            status.update(R1=MET if cooperative else NOT_MET, R2=MET if location else NOT_MET)
            self.assertEqual(evaluate_tree(p['logic'], status), MET if cooperative and location else NOT_MET)
        self.assertFalse(p['requirements']['R3']['mandatory'])
        self.assertFalse(p['requirements']['R4']['mandatory'])

    def test_inventory_recognizes_primary_and_recovery_payloads(self):
        self.assertIn('primary_record', dict(variants(self.rows[327])))
        self.assertIn('same_source_deepseek_recovery', dict(variants(self.rows[470])))

    def test_metadata_migration_preserves_rules_and_rejects_real_gaps(self):
        original = copy.deepcopy(self.rows[327]['primary_record'])
        # Exercise the old input even after the archive migration has been applied.
        if not original['notes'].get('incomplete_reasons'):
            original['notes']['incomplete_reasons'] = list(original['notes']['audience_metadata_review'])
            original['notes']['complete'] = False
            original['status'] = 'incomplete'
        fixed = repair_metadata(original)
        self.assertIsNotNone(fixed)
        for key in ('requirements', 'logic', 'provider', 'model', 'text_hash'):
            self.assertEqual(fixed.get(key), original.get(key))
        for mutate in (
            lambda n: n['incomplete_reasons'].append('missing mandatory condition'),
            lambda n: n.update(verification=[]),
            lambda n: n.update(unaccounted_units=['S10']),
            lambda n: n.update(truncated=True),
            lambda n: n['verification'][0].update(verified=False),
        ):
            unsafe = copy.deepcopy(original)
            mutate(unsafe['notes'])
            self.assertIsNone(repair_metadata(unsafe))


if __name__ == '__main__':
    unittest.main()
