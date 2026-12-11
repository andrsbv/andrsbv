import base64
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pqradar.bitcoin import analyze_outputs, hash160
from pqradar.bitcoin_scenario import analyze_scenario, equivalent_encoding, MAX_KEYS, MAX_KEY_FILE_BYTES
from pqradar.scenario_report import html_report, text_report, SCRIPT
from pqradar.cli import main

# Independently documented secp256k1 generator coordinates; synthetic only.
KEY = '0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798'
UNCOMPRESSED = '04' + KEY[2:] + '483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8'
NEGATIVE = '03' + KEY[2:]
KH = '751e76e8199196d454941c45d1b3a323f1433bd6'
UH = '91b24bf9f5288532960ac687abb035127b1d28a5'


def row(script, **extra):
    return {'scriptPubKey': script, **extra}


def coins():
    return [row('0014'+KH), row('76a914'+KH+'88ac'), row('76a914'+UH+'88ac')]


class KeyRevealTests(unittest.TestCase):
    def test_known_compressed_and_uncompressed_vectors(self):
        self.assertEqual(equivalent_encoding(bytes.fromhex(KEY)).hex(), UNCOMPRESSED)
        self.assertEqual(equivalent_encoding(bytes.fromhex(UNCOMPRESSED)).hex(), KEY)
        self.assertEqual(hash160(bytes.fromhex(UNCOMPRESSED)).hex(), UH)

    def test_odd_point_round_trip_preserves_parity(self):
        other = equivalent_encoding(bytes.fromhex(NEGATIVE))
        self.assertNotEqual(other.hex(), UNCOMPRESSED)
        self.assertEqual(equivalent_encoding(other).hex(), NEGATIVE)

    def test_exact_mode_two_new_links(self):
        report = analyze_scenario(coins(), [KEY])
        self.assertEqual(report['summary']['newly_linkable'], 2)
        self.assertEqual(report['records'][0]['scenario_matches'], [{'candidate_id':'key-0001','match_kind':'exact_sec'}])
        self.assertEqual(report['records'][2]['change'], 'no_new_link')

    def test_explicit_equivalent_mode_adds_third_link_with_provenance(self):
        report = analyze_scenario(coins(), [KEY], include_equivalent_encodings=True)
        self.assertEqual(report['summary']['newly_linkable'], 3)
        self.assertEqual(report['records'][2]['scenario_matches'][0]['match_kind'], 'equivalent_sec')

    def test_uncompressed_input_can_derive_compressed_match(self):
        report = analyze_scenario(coins(), [UNCOMPRESSED], include_equivalent_encodings=True)
        self.assertEqual(report['records'][0]['scenario_matches'][0]['match_kind'], 'equivalent_sec')
        self.assertEqual(report['records'][2]['scenario_matches'][0]['match_kind'], 'exact_sec')

    def test_negative_point_is_not_inferred(self):
        report = analyze_scenario(coins(), [NEGATIVE], include_equivalent_encodings=True)
        self.assertEqual(report['summary']['newly_linkable'], 0)

    def test_baseline_is_unchanged_and_inputs_are_not_mutated(self):
        original = coins()
        before = copy.deepcopy(original)
        baseline = analyze_outputs(original)
        report = analyze_scenario(original, [KEY], include_equivalent_encodings=True)
        self.assertEqual(original, before)
        self.assertEqual(report['baseline_summary'], baseline['summary'])
        for old, new in zip(baseline['records'], report['records']):
            self.assertEqual(old, {key:new[key] for key in old})
        self.assertEqual(report['records'][0]['assessment'], 'commitment_only')

    def test_preexisting_links_not_counted_as_new(self):
        report = analyze_scenario([row('21'+KEY+'ac')]+coins(), [KEY])
        self.assertEqual(report['summary']['newly_linkable'], 0)
        self.assertEqual(report['summary']['already_linked'], 2)
        self.assertEqual(report['candidates'][0]['matching_records'], 2)

    def test_empty_assumption_and_inventory(self):
        self.assertEqual(analyze_scenario(coins(), [])['summary']['newly_linkable'], 0)
        report = analyze_scenario([], [KEY])
        self.assertEqual(report['summary']['total'], 0)
        self.assertFalse(report['coverage']['incomplete'])

    def test_duplicate_serializations_group_indexes_without_inflating_counts(self):
        report = analyze_scenario(coins(), [KEY, KEY.upper(), KEY])
        self.assertEqual(len(report['candidates']), 1)
        self.assertEqual(report['candidates'][0]['input_indexes'], [0,1,2])
        self.assertEqual(report['summary']['newly_linkable'], 2)

    def test_two_encodings_keep_distinct_candidate_provenance(self):
        report = analyze_scenario(coins(), [KEY, UNCOMPRESSED], include_equivalent_encodings=True)
        self.assertEqual(report['summary']['newly_linkable'], 3)
        self.assertEqual(report['records'][0]['matching_candidate_count'], 2)
        self.assertEqual([m['match_kind'] for m in report['records'][0]['scenario_matches']], ['exact_sec','equivalent_sec'])

    def test_invalid_candidate_rejects_entire_scenario_without_echo(self):
        for key in ['PRIVATE_MARKER', '00'*32, '02'+'ff'*32, '04'+'00'*64, KEY+' ', KEY[:64], 3, {'wif':'PRIVATE_MARKER'}]:
            with self.subTest(type=type(key).__name__):
                with self.assertRaises(ValueError) as caught:
                    analyze_scenario(coins(), [KEY, key])
                self.assertNotIn('PRIVATE_MARKER', str(caught.exception))

    def test_candidate_count_and_shape_bounds(self):
        for values in [[KEY]*(MAX_KEYS+1), {}, KEY, None]:
            with self.assertRaises(ValueError): analyze_scenario(coins(), values)

    def test_duplicate_outpoints_cannot_be_rehabilitated_by_scenario(self):
        rows = [row('0014'+KH, txid='aa'*32, vout=1), row('0014'+KH, txid='AA'*32, vout=1)]
        report = analyze_scenario(rows,[KEY])
        self.assertEqual(report['summary']['newly_linkable'], 0)
        self.assertEqual(report['summary']['unresolved'], 2)
        self.assertTrue(report['coverage']['incomplete'])

    def test_private_fields_excluded_even_with_matching_script(self):
        report = analyze_scenario([row('0014'+KH, seed='PRIVATE_MARKER')],[KEY])
        self.assertEqual(report['records'][0]['change'], 'unresolved')
        self.assertNotIn('PRIVATE_MARKER',json.dumps(report))

    def test_local_script_does_not_promote_keys_to_observed(self):
        script='51'+'21'+KEY+'51ae'
        outer='0020'+hashlib.sha256(bytes.fromhex(script)).hexdigest()
        report = analyze_scenario([row(outer,witnessScript=script)]+coins(),[KEY])
        self.assertEqual(report['records'][0]['change'],'unresolved')
        self.assertEqual(report['baseline_summary']['key_linked'],0)
        self.assertEqual(report['summary']['newly_linkable'],2)

    def test_taproot_and_op_return_are_not_scenario_key_hashes(self):
        report = analyze_scenario([row('5120'+KEY[2:]),row('6a21'+KEY)],[KEY])
        self.assertEqual(report['summary']['newly_linkable'],0)
        self.assertTrue(all(not r['scenario_matches'] for r in report['records']))

    def test_unsupported_and_mismatched_commitments_remain_unresolved(self):
        report = analyze_scenario([row('51'),row('0014'+KH,redeemScript='51')],[KEY])
        self.assertEqual(report['summary']['unresolved'],2)
        self.assertTrue(report['coverage']['incomplete'])

    def test_duplicate_scripts_are_records_not_holdings(self):
        report = analyze_scenario([row('0014'+KH)]*10,[KEY])
        self.assertEqual(report['summary']['newly_linkable'],10)
        self.assertEqual(report['candidates'][0]['newly_linkable_records'],10)

    def test_report_privacy_for_keys_scripts_identifiers_and_labels(self):
        rows=[row('0014'+KH,txid='ab'*32,vout=42,address='PRIVATE_ADDRESS',amount='923.4567',label='PRIVATE_LABEL')]
        report=analyze_scenario(rows,[KEY],include_equivalent_encodings=True)
        for rendered in [json.dumps(report),html_report(report),text_report(report)]:
            for private in [KEY,UNCOMPRESSED,KH,'ab'*32,'PRIVATE_ADDRESS','923.4567','PRIVATE_LABEL']:
                self.assertNotIn(private,rendered)

    def test_html_escapes_evidence_and_binds_script_csp(self):
        report=analyze_scenario(coins(),[KEY])
        report['records'][0]['evidence']='<img src=x onerror=alert(1)>\u202e'
        rendered=html_report(report)
        self.assertNotIn('<img src=x',rendered)
        self.assertNotIn('\u202e',rendered)
        digest=base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-"+digest+"'",rendered)

    def test_network_is_never_used_and_results_are_deterministic(self):
        with patch('socket.socket',side_effect=AssertionError('No network')):
            a=analyze_scenario(coins(),[KEY])
            self.assertEqual(a,analyze_scenario(coins(),[KEY]))


class ScenarioCliTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.inventory=self.root/'coins.json'
        self.keys=self.root/'keys.json'
        self.inventory.write_text(json.dumps(coins()))
        self.keys.write_text(json.dumps([KEY]))

    def cli(self,*options):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            try: code=main(['bitcoin-scenario',str(self.inventory),'--public-keys',str(self.keys),*options])
            except SystemExit as exc: code=exc.code
        return code,out.getvalue(),err.getvalue()

    def test_formats_and_equivalent_flag(self):
        for fmt in ['text','json','html']:
            code,out,_=self.cli('--format',fmt)
            self.assertEqual(code,0)
            self.assertIn('output-0001',out)
        code,out,_=self.cli('--format','json','--include-equivalent-encodings')
        self.assertEqual(json.loads(out)['summary']['newly_linkable'],3)

    def test_opt_in_gate_and_incomplete_precedence(self):
        self.assertEqual(self.cli('--fail-on-new-link')[0],1)
        self.inventory.write_text(json.dumps(coins()+[row('51')]))
        code,out,_=self.cli('--format','json','--fail-on-new-link')
        self.assertEqual(code,2)
        self.assertEqual(json.loads(out)['summary']['newly_linkable'],2)

    def test_gate_ignores_existing_links(self):
        self.inventory.write_text(json.dumps([row('21'+KEY+'ac')]+coins()))
        self.assertEqual(self.cli('--fail-on-new-link')[0],0)

    def test_both_input_files_are_protected_even_via_hardlink(self):
        for source in [self.inventory,self.keys]:
            original=source.read_bytes()
            self.assertEqual(self.cli('--output',str(source),'--force')[0],2)
            alias=self.root/'hardlink'
            os.link(source,alias)
            self.assertEqual(self.cli('--output',str(alias),'--force')[0],2)
            alias.unlink()
            self.assertEqual(source.read_bytes(),original)

    def test_key_file_size_bound(self):
        self.keys.write_bytes(b' '*(MAX_KEY_FILE_BYTES+1))
        self.assertEqual(self.cli()[0],2)

    def test_key_file_symlink_and_fifo_rejected(self):
        self.keys.unlink()
        self.keys.symlink_to(self.inventory)
        self.assertEqual(self.cli()[0],2)
        self.keys.unlink()
        if hasattr(os,'mkfifo'):
            os.mkfifo(self.keys)
            self.assertEqual(self.cli()[0],2)

    def test_malformed_key_json_rejected_without_echo(self):
        for raw in ['[NaN]','[Infinity]','["PRIVATE_MARKER"]','{"key":"PRIVATE_MARKER","key":"other"}','['*2000+']'*2000]:
            self.keys.write_text(raw)
            code,out,err=self.cli()
            self.assertEqual(code,2)
            self.assertNotIn('PRIVATE_MARKER',out+err)

    def test_output_is_private_and_needs_explicit_overwrite(self):
        path=self.root/'report.html'
        self.assertEqual(self.cli('--format','html','--output',str(path))[0],0)
        self.assertEqual(path.stat().st_mode & 0o777,0o600)
        self.assertEqual(self.cli('--format','html','--output',str(path))[0],2)
        self.assertEqual(self.cli('--format','html','--output',str(path),'--force')[0],0)

    def test_missing_and_empty_inputs(self):
        self.keys.write_text('[]')
        self.assertEqual(self.cli('--fail-on-new-link')[0],0)
        self.inventory.write_text('[]')
        self.assertEqual(self.cli()[0],0)
        self.keys.unlink()
        self.assertEqual(self.cli()[0],2)
