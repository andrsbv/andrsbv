import base64
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pqradar.bitcoin import analyze_outputs, classify, hash160, load_outputs, MAX_EXPORT_BYTES, MAX_OUTPUTS
from pqradar.bitcoin_report import html_report, SCRIPT
from pqradar.cli import main

# Public SEC test point (secp256k1 generator); never use these synthetic scripts for funds.
KEY = '0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798'
KEY_UNCOMPRESSED = '04' + KEY[2:] + '483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8'
KEY_HASH = '751e76e8199196d454941c45d1b3a323f1433bd6'
P2PK = '21' + KEY + 'ac'
P2WPKH = '0014' + KEY_HASH
P2PKH = '76a914' + KEY_HASH + '88ac'
P2TR = '5120' + KEY[2:]
MULTISIG = '51' + '21' + KEY + '51ae'


def row(script, **kwargs):
    return {'scriptPubKey': script, **kwargs}


def p2sh(script):
    return 'a914' + hash160(bytes.fromhex(script)).hex() + '87'


def p2wsh(script):
    return '0020' + hashlib.sha256(bytes.fromhex(script)).hexdigest()


class BitcoinEvidenceTests(unittest.TestCase):
    def test_known_hash160_public_key_vector(self):
        self.assertEqual(hash160(bytes.fromhex(KEY)).hex(), KEY_HASH)

    def test_visible_and_linked_key_evidence(self):
        report = analyze_outputs([row(P2PK), row(P2WPKH), row(P2PKH), row(P2TR)])
        self.assertEqual([x['assessment'] for x in report['records']], ['key_visible','key_linked','key_linked','key_visible'])
        self.assertEqual(report['records'][1]['linked_records'], ['output-0001'])
        self.assertEqual(report['summary']['key_linked'], 2)

    def test_hash_only_is_not_safe_verdict(self):
        report = analyze_outputs([row(P2WPKH)])
        self.assertEqual(report['records'][0]['assessment'], 'commitment_only')
        self.assertIn('prior spend', report['records'][0]['evidence'])

    def test_taproot_does_not_feed_sec_index(self):
        report = analyze_outputs([row(P2TR), row(P2WPKH)])
        self.assertEqual(report['records'][1]['assessment'], 'commitment_only')

    def test_exact_sec_serialization_only(self):
        report = analyze_outputs([row('41'+KEY_UNCOMPRESSED+'ac'), row(P2WPKH)])
        self.assertEqual(report['records'][0]['assessment'], 'key_visible')
        self.assertEqual(report['records'][1]['assessment'], 'commitment_only')

    def test_bare_multisig_feeds_public_index(self):
        report = analyze_outputs([row(MULTISIG), row(P2PKH)])
        self.assertEqual(report['records'][0]['script_type'], 'bare_multisig')
        self.assertEqual(report['records'][1]['assessment'], 'key_linked')

    def test_multisig_threshold_and_count_must_match(self):
        self.assertEqual(classify(bytes.fromhex('52'+'21'+KEY+'51ae')).kind, 'unknown')
        self.assertEqual(classify(bytes.fromhex('51'+'21'+KEY+'52ae')).kind, 'unknown')

    def test_noncanonical_push_is_not_guessed(self):
        self.assertEqual(analyze_outputs([row('4c21'+KEY+'ac')])['records'][0]['assessment'], 'unsupported')

    def test_op_return_key_bytes_do_not_feed_index(self):
        report = analyze_outputs([row('6a21'+KEY), row(P2WPKH)])
        self.assertEqual(report['records'][0]['assessment'], 'unspendable_template')
        self.assertEqual(report['records'][1]['assessment'], 'commitment_only')

    def test_local_witness_script_is_verified_but_not_public_evidence(self):
        report = analyze_outputs([row(p2wsh(MULTISIG), witnessScript=MULTISIG), row(P2WPKH)])
        local = report['records'][0]
        self.assertEqual(local['assessment'], 'script_policy_unknown')
        self.assertEqual(local['local_commitments'][0]['template'], 'bare_multisig')
        self.assertEqual(report['records'][1]['assessment'], 'commitment_only')

    def test_nested_script_commitments(self):
        witness_program = p2wsh(MULTISIG)
        report = analyze_outputs([row(p2sh(witness_program), redeemScript=witness_program, witnessScript=MULTISIG)])
        self.assertEqual(len(report['records'][0]['local_commitments']), 2)
        self.assertFalse(report['coverage']['incomplete'])

    def test_redeem_script_mismatch_is_invalid(self):
        report = analyze_outputs([row(p2sh(P2WPKH), redeemScript=MULTISIG)])
        self.assertEqual(report['records'][0]['input_error'], 'redeem_script_commitment_mismatch')
        self.assertTrue(report['coverage']['incomplete'])

    def test_witness_script_mismatch_is_invalid(self):
        report = analyze_outputs([row(p2wsh(MULTISIG), witnessScript=P2PK)])
        self.assertEqual(report['records'][0]['input_error'], 'witness_script_commitment_mismatch')

    def test_unattached_script_preimages_rejected(self):
        report = analyze_outputs([row(P2PK, redeemScript=P2WPKH), row(P2PKH, witnessScript=MULTISIG)])
        self.assertEqual(report['summary']['invalid'], 2)

    def test_bitcoin_core_safe_flag_is_not_quantum_security(self):
        report = analyze_outputs([row(P2TR, safe=True), row(P2WPKH, safe=False)])
        self.assertEqual([x['assessment'] for x in report['records']], ['key_visible','commitment_only'])

    def test_reused_metadata_is_reported_without_inventing_history(self):
        report = analyze_outputs([row(P2WPKH,reused=True),row(P2WPKH,reused=False),row(P2WPKH)])
        self.assertEqual(report['summary']['reuse_reported'], 1)
        self.assertTrue(all(x['assessment']=='commitment_only' for x in report['records']))
        self.assertEqual([x['reused_reported'] for x in report['records']], [True,False,None])

    def test_invalid_reuse_flag_not_coerced(self):
        self.assertEqual(analyze_outputs([row(P2PK,reused='false')])['summary']['invalid'], 1)

    def test_invalid_point_and_field_range(self):
        for script in ['5120'+'ff'*32, '21'+'02'+'ff'*32+'ac', '41'+'04'+'00'*64+'ac']:
            with self.subTest(script=script):
                self.assertEqual(analyze_outputs([row(script)])['summary']['invalid'],1)

    def test_empty_malformed_or_oversized_scripts(self):
        for script in ['', 'xyz', '0', '00 '*8, '00'*10001, None, 123]:
            with self.subTest(script_type=type(script).__name__):
                self.assertEqual(analyze_outputs([row(script)])['summary']['invalid'],1)

    def test_future_witness_template_is_unknown(self):
        self.assertEqual(analyze_outputs([row('5220'+'00'*32)])['summary']['unsupported'], 1)

    def test_duplicate_outpoints_all_excluded_from_links(self):
        coins=[row(P2PK,txid='aa'*32,vout=0),row(P2TR,txid='AA'*32,vout=0),row(P2WPKH)]
        report=analyze_outputs(coins)
        self.assertEqual(report['summary']['invalid'],2)
        self.assertEqual(report['records'][2]['assessment'],'commitment_only')

    def test_different_outputs_same_script_are_distinct_records(self):
        report=analyze_outputs([row(P2PK,txid='aa'*32,vout=0),row(P2PK,txid='aa'*32,vout=1),row(P2WPKH)])
        self.assertEqual(report['records'][2]['matching_output_count'],2)

    def test_invalid_outpoint_metadata(self):
        for values in [{'txid':'bad','vout':0},{'txid':'aa'*32},{'vout':0},{'txid':'aa'*32,'vout':True},{'txid':'aa'*32,'vout':-1}]:
            self.assertEqual(analyze_outputs([row(P2PK,**values)])['summary']['invalid'],1)

    def test_links_are_bounded_with_visible_full_count(self):
        report=analyze_outputs([row(P2PK) for _ in range(10)]+[row(P2WPKH)])
        linked=report['records'][-1]
        self.assertEqual(len(linked['linked_records']),8)
        self.assertEqual(linked['matching_output_count'],10)

    def test_private_fields_rejected_without_echo(self):
        report=analyze_outputs([row(P2PK,mnemonic='DO_NOT_COPY_THIS')])
        self.assertEqual(report['summary']['invalid'],1)
        self.assertNotIn('DO_NOT_COPY_THIS',json.dumps(report))

    def test_wallet_identifiers_and_values_not_in_reports(self):
        report=analyze_outputs([row(P2PK,txid='ab'*32,vout=7,address='PRIVATE_ADDRESS',amount='123.456789',label='<script>alert(1)</script>',desc='PRIVATE_DESCRIPTOR')])
        for output in (json.dumps(report),html_report(report)):
            for secret in ['ab'*32, 'PRIVATE_ADDRESS','123.456789','<script>alert(1)</script>','PRIVATE_DESCRIPTOR',KEY,P2PK]:
                self.assertNotIn(secret,output)

    def test_html_escapes_text_and_uses_exact_script_hash(self):
        report=analyze_outputs([row(P2PK)])
        report['records'][0]['evidence']='<img src=x onerror=alert(1)>\u202e'
        output=html_report(report)
        self.assertNotIn('<img src=x',output)
        self.assertNotIn('\u202e',output)
        digest=base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-"+digest+"'",output)
        self.assertNotIn('<script src=',output)

    def test_empty_inventory_is_valid_but_not_secure_claim(self):
        report=analyze_outputs([])
        self.assertFalse(report['coverage']['incomplete'])
        self.assertIn('does not establish wallet security',html_report(report))

    def test_top_level_type_and_count_bounds(self):
        for value in [{},'data',[{}]*(MAX_OUTPUTS+1)]:
            with self.assertRaises(ValueError): analyze_outputs(value)

    def test_network_is_never_used(self):
        with patch('socket.socket',side_effect=AssertionError('No network')):
            self.assertEqual(analyze_outputs([row(P2PK),row(P2WPKH)])['summary']['key_linked'],1)


class BitcoinInputAndCliTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.input=self.root/'coins.json'
        self.input.write_text(json.dumps([row(P2PK),row(P2WPKH)]))

    def cli(self,*args):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            try: code=main(list(args))
            except SystemExit as exc: code=exc.code
        return code,out.getvalue(),err.getvalue()

    def test_json_text_and_html_cli(self):
        for format in ['json','html','text']:
            code,output,_=self.cli('bitcoin',str(self.input),'--format',format)
            self.assertEqual(code,0)
            self.assertIn('output-0001',output)

    def test_opt_in_gate_and_incomplete_precedence(self):
        self.assertEqual(self.cli('bitcoin',str(self.input),'--fail-on-public-key')[0],1)
        self.input.write_text(json.dumps([row(P2PK),row('51')]))
        self.assertEqual(self.cli('bitcoin',str(self.input),'--fail-on-public-key')[0],2)

    def test_no_key_exposure_gate_on_hash_only(self):
        self.input.write_text(json.dumps([row(P2WPKH)]))
        self.assertEqual(self.cli('bitcoin',str(self.input),'--fail-on-public-key')[0],0)

    def test_duplicate_json_keys_rejected_without_echo(self):
        self.input.write_text('[{"scriptPubKey":"SECRET","scriptPubKey":"51"}]')
        code,out,err=self.cli('bitcoin',str(self.input))
        self.assertEqual(code,2)
        self.assertNotIn('SECRET',out+err)

    def test_nonfinite_json_and_deep_nesting_rejected(self):
        for text in ['[NaN]','[Infinity]','['*2000+']'*2000]:
            self.input.write_text(text)
            self.assertEqual(self.cli('bitcoin',str(self.input))[0],2)

    def test_file_size_limit(self):
        self.input.write_bytes(b' '*(MAX_EXPORT_BYTES+1))
        with self.assertRaises(ValueError): load_outputs(self.input)

    def test_symlink_input_rejected(self):
        alias=self.root/'alias.json'
        alias.symlink_to(self.input)
        self.assertEqual(self.cli('bitcoin',str(alias))[0],2)

    def test_fifo_input_and_output_do_not_block(self):
        if not hasattr(os,'mkfifo'): self.skipTest('FIFO unavailable')
        fifo=self.root/'pipe'
        os.mkfifo(fifo)
        self.assertEqual(self.cli('bitcoin',str(fifo))[0],2)
        self.assertEqual(self.cli('bitcoin',str(self.input),'--output',str(fifo),'--force')[0],2)

    def test_same_input_output_rejected(self):
        original=self.input.read_bytes()
        self.assertEqual(self.cli('bitcoin',str(self.input),'--output',str(self.input),'--force')[0],2)
        self.assertEqual(self.input.read_bytes(),original)

    def test_private_report_permissions_and_no_overwrite(self):
        output=self.root/'report.html'
        self.assertEqual(self.cli('bitcoin',str(self.input),'--format','html','--output',str(output))[0],0)
        if os.name=='posix': self.assertEqual(output.stat().st_mode&0o777,0o600)
        self.assertEqual(self.cli('bitcoin',str(self.input),'--output',str(output))[0],2)
        self.assertEqual(self.cli('bitcoin',str(self.input),'--output',str(output),'--force')[0],0)

    def test_malformed_utf8_and_json(self):
        for data in [b'\xff',b'{not valid']:
            self.input.write_bytes(data)
            self.assertEqual(self.cli('bitcoin',str(self.input))[0],2)

    def test_report_is_deterministic(self):
        self.assertEqual(load_outputs(self.input),load_outputs(self.input))
