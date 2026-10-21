import json
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
from companion.packaging import prepare_extension, validate_target, host_for_config


class ExtensionPackaging(unittest.TestCase):
    def test_versioned_qa_target_cannot_override_production(self):
        self.assertEqual(host_for_config({}), 'com.horizonte.downloader')
        self.assertEqual(host_for_config({'qa':True}), 'com.horizonte.downloader.qa')
        name='com.horizonte.downloader.qa0992'
        self.assertEqual(host_for_config({'qa':True,'qa_host':name}),name)
        for config in ({'qa':False,'qa_host':name},{'qa':True,'qa_host':'com.horizonte.downloader'},{'qa':True,'qa_host':'other.host'},{'qa':True,'qa_host':'com.horizonte.downloader.qa/../../stable'}):
            with self.assertRaises(ValueError):host_for_config(config)
        with tempfile.TemporaryDirectory() as temp:
            source=Path(__file__).resolve().parents[1]/'companion/extension'
            prepare_extension(source,temp,qa=True,host_name=name)
            validate_target(temp,qa=True,host_name=name)
            with self.assertRaises(ValueError):validate_target(temp,qa=True)

    def test_both_flavours_preserve_identity_and_select_only_their_host(self):
        source=Path(__file__).resolve().parents[1]/'companion/extension'
        original={p.name:p.read_bytes() for p in source.iterdir() if p.is_file()}
        with tempfile.TemporaryDirectory() as temp:
            for qa in (False,True):
                destination=Path(temp)/str(qa)
                prepare_extension(source,destination,qa=qa)
                validate_target(destination,qa=qa)
                before=json.loads(original['manifest.json'])
                after=json.loads((destination/'manifest.json').read_text(encoding='utf-8'))
                for key in ('key','permissions','icons','action','version'):
                    self.assertEqual(before[key],after[key])
                with self.assertRaisesRegex(ValueError,'MISMATCH'):
                    validate_target(destination,qa=not qa)
                for name in ('popup.html','popup.js','popup.css','background.js'):
                    self.assertEqual(original[name],(destination/name).read_bytes())
        self.assertEqual(original,{p.name:p.read_bytes() for p in source.iterdir() if p.is_file()})

    def test_source_cannot_be_rewritten(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):prepare_extension(temp,temp,qa=True)

    def test_assistant_refuses_mismatched_extension_before_registering(self):
        from app.companion_assistant import CompanionAssistant
        source=Path(__file__).resolve().parents[1]/'companion/extension'
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);base=root/'companion';base.mkdir()
            (base/'HorizonteCompanionHost.exe').write_bytes(b'not executed')
            (base/'host_config.json').write_text('{"application":"../app.exe","qa":true}',encoding='utf-8')
            extension=base/'extension';prepare_extension(source,extension,qa=False)
            statuses=[];dialog=SimpleNamespace(words=list(map(str,range(11))),status=SimpleNamespace(setText=statuses.append))
            with patch('app.companion_assistant.root',return_value=root),patch('app.companion_assistant.extension_directory',return_value=extension),patch('app.companion_assistant.subprocess.run') as register:
                CompanionAssistant.prepare_host(dialog)
                register.assert_not_called();self.assertEqual(statuses[-1],'9')
                prepare_extension(source,extension,qa=True);register.return_value.returncode=0
                CompanionAssistant.prepare_host(dialog)
                register.assert_called_once();self.assertEqual(statuses[-1],'10')
