import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from app.ui import Window,STYLE
from app.download_workspace import parse_links
from app.download_queue import DownloadQueue


@unittest.skip('r6: tests the 0.9.11 Baixar redesign (download_workspace), reverted in 0.9.12 and absent from the macOS line')
class Download0911(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setStyleSheet(STYLE)

    def setUp(self):
        root=Path('data/download-0911/unit-extra');root.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=root);self.env=patch.dict(os.environ,DOWNLOADER_DATA=self.temp.name);self.env.start()
        self.w=Window();self.q=self.w.download_queue;self.q.user_paused=True

    def tearDown(self):
        self.q.auto_run=False;self.q.active_id=None;self.w._closing=True;self.w.close();self.app.processEvents();self.env.stop();self.temp.cleanup()

    def test_invalid_and_duplicate_batch_members(self):
        valid,invalid=parse_links('https://example.org/a\nhttps://example.org/a\nbad\nhttps://user:pass@example.org/b')
        self.assertEqual(valid,['https://example.org/a']);self.assertEqual(len(invalid),2)

    def test_mix_is_explicit_and_bounded(self):
        first,second,cancel=object(),object(),object()
        with patch('app.queue_view.QMessageBox') as box,patch('app.queue_view.QInputDialog.getItem',return_value=('20',True)):
            box.return_value.addButton.side_effect=[first,second,cancel];box.return_value.clickedButton.return_value=second
            scope=self.q.scope('https://www.youtube.com/watch?v=abcdefghijk&list=RDabcdefghijk')
        self.assertEqual(scope,dict(scope='mix',mix_limit=20))
        self.assertEqual(self.q.model.items,[])

    def test_mix_cancel_and_unbounded_radio_url_create_no_task(self):
        with self.assertRaises(ValueError):self.q.scope('https://www.youtube.com/playlist?list=RDabcdefghijk')
        self.assertEqual(self.q.model.items,[])

    def test_distinct_mix_caps_are_snapshotted_per_url(self):
        policy=self.q.policy();ids=self.q.model.add(['https://example.org/a','https://example.org/b'],policy,scopes=[dict(scope='mix',mix_limit=10),dict(scope='mix',mix_limit=50)])
        self.assertEqual([self.q.model.get(i)['job']['mix_limit'] for i in ids],[10,50]);self.assertNotIn('mix_limit',policy)
        self.assertEqual(DownloadQueue(self.q.model.path).items,self.q.model.items)

    def test_individual_destination_does_not_overwrite_global_store(self):
        p=self.w.download_workspace;before=p.defaults.destination.text();self.w.destination.setText(str(Path(self.temp.name)/'individual'))
        self.assertEqual(p.defaults.destination.text(),before);self.assertNotEqual(self.w.store.get('destination'),self.w.destination.text())

    def test_closed_details_stay_closed_after_queue_refresh(self):
        p=self.w.download_workspace;self.w.resize(1672,1000);p.hide_details();self.q.refresh()
        self.assertTrue(p.right_scroll.isHidden())

    def test_pending_playlist_edit_keeps_exact_selected_entries(self):
        policy=self.q.policy();playlist=dict(title='Subset',url='https://example.org/list',items=[dict(index=1),dict(index=2)])
        policy.update(action='playlist_download',playlist=playlist,selected=[2],policy={k:policy[k] for k in ('kind','container','height')})
        identity=self.q.model.add([playlist['url']],policy)[0];p=self.w.download_workspace;p.show_item(identity)
        p.task_options.height.setCurrentIndex(p.task_options.height.findData(720));p.apply_item();job=self.q.model.get(identity)['job']
        self.assertEqual(job['action'],'playlist_download');self.assertEqual(job['selected'],[2]);self.assertEqual(job['policy']['height'],720)

    def test_user_splitter_sizes_survive_queue_refresh(self):
        self.w.show();self.w.resize(1672,1000);self.app.processEvents();p=self.w.download_workspace;p.details_closed=False;p.adapt();self.app.processEvents()
        p.splitter.setSizes([280,700,310]);before=p.splitter.sizes();self.q.refresh();self.app.processEvents();self.assertEqual(p.splitter.sizes(),before)
