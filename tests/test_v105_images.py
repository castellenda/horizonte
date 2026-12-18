"""v1.0.5: Imagens (YouTube thumbnails, Instagram photos, Companion 'Baixar imagens')."""
import json, os, re, sys, tempfile, time, unittest, uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication
from app import images
ROOT = Path(__file__).resolve().parents[1]


def picture(width, height, kind='JPG', alpha=False):
    image = QImage(width, height, QImage.Format.Format_ARGB32 if alpha else QImage.Format.Format_RGB32)
    image.fill(QColor(0, 120, 200, 128 if alpha else 255))
    data = QByteArray(); buffer = QBuffer(data); buffer.open(QIODevice.OpenModeFlag.WriteOnly); image.save(buffer, kind)
    return bytes(data)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.env = patch.dict(os.environ, DOWNLOADER_DATA=self.temp.name); self.env.start()
    def tearDown(self): self.env.stop(); self.temp.cleanup()


class Sources(unittest.TestCase):
    def test_detects_youtube_and_instagram_links(self):
        for url in ('https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=3', 'https://youtu.be/dQw4w9WgXcQ', 'https://www.youtube.com/shorts/dQw4w9WgXcQ'):
            self.assertEqual(images.youtube_id(url), 'dQw4w9WgXcQ'); self.assertEqual(images.detect(url), 'youtube')
        for url in ('https://www.instagram.com/p/C1abcDEF_gh/', 'https://instagram.com/p/C1abcDEF_gh/?img_index=2', 'https://www.instagram.com/fulano/p/C1abcDEF_gh/'):
            self.assertEqual(images.instagram_code(url), 'C1abcDEF_gh'); self.assertEqual(images.detect(url), 'instagram')
        for url in ('youtube.com/watch?v=dQw4w9WgXcQ', 'www.youtube.com/watch?v=dQw4w9WgXcQ', 'youtu.be/dQw4w9WgXcQ'):
            self.assertEqual(images.youtube_id(url), 'dQw4w9WgXcQ')
        self.assertEqual(images.instagram_code('instagram.com/p/C1abcDEF_gh/'), 'C1abcDEF_gh')
        for url in ('https://example.org/x.jpg', 'https://www.youtube.com/playlist?list=PL1', 'https://www.instagram.com/fulano/', 'nada'):
            self.assertIsNone(images.detect(url))

    def test_only_https_image_cdns_are_fetched(self):
        self.assertTrue(images.allowed_image_url('https://i.ytimg.com/vi/x/maxresdefault.jpg'))
        self.assertTrue(images.allowed_image_url('https://scontent-gru1-1.cdninstagram.com/v/t51/1.jpg?x=1'))
        for url in ('http://i.ytimg.com/vi/x/a.jpg', 'https://evil.example/a.jpg', 'https://u:p@i.ytimg.com/a.jpg', 'file:///etc/passwd'):
            self.assertFalse(images.allowed_image_url(url))
        with self.assertRaises(images.ImageError) as ctx: images.fetch('https://example.org/a.jpg')
        self.assertEqual(ctx.exception.code, 'INVALID_URL')


class YouTube(Base):
    def test_sizes_skip_missing_and_placeholder_thumbnails(self):
        sizes = {'maxresdefault': None, 'sddefault': picture(640, 480), 'hqdefault': picture(480, 360), 'mqdefault': picture(120, 90)}
        def fetcher(url, **kw):
            if 'oembed' in url: return json.dumps({'title': 'Vídeo X', 'author_name': 'Canal'}).encode()
            data = sizes[url.rsplit('/', 1)[1][:-4]]
            if data is None: raise images.ImageError('NOT_FOUND', 'x')
            return data
        result = images.analyze('https://youtu.be/dQw4w9WgXcQ', fetcher)
        self.assertEqual(result['title'], 'Vídeo X'); self.assertEqual(result['author'], 'Canal')
        self.assertEqual([(s['key'], s['width'], s['height']) for s in result['sizes']], [('sddefault', 640, 480), ('hqdefault', 480, 360)])

    def test_no_thumbnail_is_a_clear_error(self):
        def fetcher(url, **kw): raise images.ImageError('NOT_FOUND', 'x')
        with self.assertRaises(images.ImageError) as ctx: images.analyze_youtube('https://youtu.be/dQw4w9WgXcQ', fetcher)
        self.assertEqual(ctx.exception.code, 'NOT_FOUND')


class Instagram(Base):
    EMBED = ('<span class="UsernameText">fulano</span><script>{\\"shortcode_media\\":{\\"display_url\\":\\"https:\\/\\/scontent.cdninstagram.com\\/a0.jpg\\",'
             '\\"edge_sidecar_to_children\\":{\\"edges\\":[{\\"node\\":{\\"is_video\\":false,\\"display_url\\":\\"https:\\/\\/scontent.cdninstagram.com\\/a1.jpg?x=1\\u0026y=2\\"}},'
             '{\\"node\\":{\\"is_video\\":true,\\"display_url\\":\\"https:\\/\\/scontent.cdninstagram.com\\/v.jpg\\"}},'
             '{\\"node\\":{\\"is_video\\":false,\\"display_url\\":\\"https:\\/\\/scontent.cdninstagram.com\\/a3.jpg\\"}}]}}}</script>')

    def test_carousel_children_in_order_without_videos(self):
        found, author = images.parse_instagram_embed(self.EMBED)
        self.assertEqual(author, 'fulano')
        self.assertEqual([(i['kind'], i['url']) for i in found], [('image', 'https://scontent.cdninstagram.com/a1.jpg?x=1&y=2'),
                         ('video', ''), ('image', 'https://scontent.cdninstagram.com/a3.jpg')][::2])

    def test_double_escaped_embed_of_a_real_carousel(self):
        # Shape of instagram.com/p/<code>/embed/captioned/ in Nov 2026 (JSON inside a JSON string)
        page = ('<span class="UsernameText">governosc</span>{\\"shortcode_media\\":{\\"display_url\\":\\"https:\\\\\\/\\\\\\/x.fna.fbcdn.net\\\\\\/p0.jpg\\",'
                '\\"edge_sidecar_to_children\\":{\\"edges\\":[' + ','.join(
                    '{\\"node\\":{\\"is_video\\":%s,\\"display_url\\":\\"https:\\\\\\/\\\\\\/x.fna.fbcdn.net\\\\\\/p%d.jpg?k=N\\\\u00253D\\"%s}}'
                    % ('true' if n == 3 else 'false', n, ',\\"video_url\\":\\"https:\\\\\\/\\\\\\/x.fna.fbcdn.net\\\\\\/v3.mp4\\"' if n == 3 else '')
                    for n in range(1, 11)) + ']}}}')
        found, author = images.parse_instagram_embed(page)
        self.assertEqual(author, 'governosc'); self.assertEqual(len(found), 10)
        self.assertEqual(found[0]['url'], 'https://x.fna.fbcdn.net/p1.jpg?k=N%3D')
        self.assertEqual((found[2]['kind'], found[2]['url'], found[2]['preview']), ('video', 'https://x.fna.fbcdn.net/v3.mp4', 'https://x.fna.fbcdn.net/p3.jpg?k=N%3D'))

    def test_yt_dlp_product_gives_photos_and_videos_in_order(self):
        cand = lambda name, w: {'url': 'https://scontent.cdninstagram.com/%s.jpg' % name, 'width': w, 'height': w}
        product = {'user': {'username': 'fulano'}, 'carousel_media': [
            {'media_type': 1, 'image_versions2': {'candidates': [cand('small', 320), cand('big', 1080)]}},
            {'media_type': 2, 'image_versions2': {'candidates': [cand('cover', 1080)]},
             'video_versions': [{'url': 'https://scontent.cdninstagram.com/v.mp4', 'width': 720, 'height': 1280}]}]}
        items, author = images.items_from_product(product)
        self.assertEqual(author, 'fulano')
        self.assertEqual([(i['index'], i['kind'], i['url'].rsplit('/', 1)[1]) for i in items], [(1, 'image', 'big.jpg'), (2, 'video', 'v.mp4')])
        with patch.object(images, 'instagram_product', lambda url: product):
            result = images.analyze('https://www.instagram.com/p/C1abcDEF_gh/', lambda url, **kw: picture(100, 125))
        self.assertEqual([i['kind'] for i in result['images']], ['image', 'video'])

    def test_single_photo_from_embedded_image(self):
        page = '<a class="UsernameText">beltrano</a><img class="EmbeddedMediaImage" alt="" src="https://scontent.cdninstagram.com/one.jpg?a=1&amp;b=2">'
        found, author = images.parse_instagram_embed(page)
        self.assertEqual(([i['url'] for i in found], author), (['https://scontent.cdninstagram.com/one.jpg?a=1&b=2'], 'beltrano'))

    def test_analyze_downloads_each_photo_and_names_the_post(self):
        def fetcher(url, **kw):
            return self.EMBED.encode() if 'embed' in url else picture(1080, 1350)
        with patch.object(images, 'instagram_product', lambda url: None):
            result = images.analyze('https://www.instagram.com/p/C1abcDEF_gh/', fetcher)
        self.assertEqual([i['index'] for i in result['images']], [1, 2]); self.assertEqual(result['author'], 'fulano')
        self.assertEqual(images.instagram_stem(result, 2), 'fulano – post C1abcDEF_gh – 2')

    def test_private_post_points_to_the_companion(self):
        with self.assertRaises(images.ImageError) as ctx, patch.object(images, 'instagram_product', lambda url: 1 / 0):
            images.analyze('https://www.instagram.com/p/C1abcDEF_gh/', lambda url, **kw: b'<html>Login</html>')
        self.assertEqual(ctx.exception.code, 'NEEDS_BROWSER'); self.assertIn('Companion', str(ctx.exception))


class Saving(Base):
    def test_original_jpg_and_png_are_verified_and_never_overwrite(self):
        folder = Path(self.temp.name) / 'Downloads' / 'Imagens'
        first = images.save(picture(64, 48), folder, 'Canal: vídeo/1?', 'original')
        self.assertTrue(first['path'].endswith('Canal  vídeo 1.jpg') or Path(first['path']).name.startswith('Canal'))
        self.assertNotRegex(Path(first['path']).name, r'[:/?]')
        second = images.save(picture(64, 48), folder, 'Canal: vídeo/1?', 'original')
        self.assertNotEqual(first['path'], second['path']); self.assertIn('(2)', second['path'])
        png = images.save(picture(64, 48), folder, 'x', 'png'); self.assertTrue(png['path'].endswith('.png'))
        self.assertEqual(bytes(Path(png['path']).read_bytes()[:4]), b'\x89PNG')
        jpg = images.save(picture(32, 32, 'PNG', alpha=True), folder, 'y', 'jpg'); self.assertTrue(jpg['path'].endswith('.jpg'))
        self.assertTrue(jpg['verification']['decoded_without_errors']); self.assertEqual((jpg['width'], jpg['height']), (32, 32))
        self.assertFalse(list(folder.glob('.*.part')))
        with self.assertRaises(images.ImageError): images.save(b'not an image', folder, 'z')

    def test_saved_images_enter_history_and_the_image_filter(self):
        from app.storage import Store
        store = Store()
        saved = images.save(picture(64, 48), Path(self.temp.name) / 'Imagens', 'a')
        record_id = images.record(store, saved, 'https://www.instagram.com/p/C1abcDEF_gh/', 'fulano – post C1abcDEF_gh', 'fulano')
        self.assertTrue(record_id)
        self.assertEqual(store.history_count('image'), 1); self.assertEqual(store.history_count('video'), 0); self.assertEqual(store.history_count(), 1)
        row = store.history(10, 0, 'image')[0]
        self.assertEqual((row['content_type'], row['platform'], row['format']), ('image', 'Instagram', 'jpg'))
        self.assertEqual(store.history(10, 0, 'bogus')[0]['id'], row['id'])


class Page(Base):
    def window(self):
        from app.ui import Window
        w = Window(); w.download_queue.user_paused = True; w.download_queue.auto_run = False
        w.destination.setText(str(Path(self.temp.name) / 'Downloads'))
        self.addCleanup(lambda: (setattr(w, '_closing', True), w.close(), self.app.processEvents()))
        return w

    def wait(self, page, token):
        for _ in range(400):
            self.app.processEvents()
            if token not in page.pending: return
            time.sleep(.01)
        self.fail('job did not finish')

    def test_navigation_has_the_images_page_after_download(self):
        w = self.window()
        self.assertEqual(list(w.nav_buttons)[:2], ['download', 'images'])
        w.navigate('images'); self.assertIs(w.pages.currentWidget(), w.images_page)
        self.assertEqual(w.images_page.folder(), Path(w.destination.text()) / 'Imagens')

    def test_instagram_selection_saves_only_chosen_photos_in_post_order(self):
        w = self.window(); page = w.images_page
        page.url.setText('https://www.instagram.com/p/C1abcDEF_gh/')
        page.show_analysis(dict(source='instagram', url='https://www.instagram.com/p/C1abcDEF_gh/', id='C1abcDEF_gh', author='fulano', title='t',
                                images=[dict(index=i, url='https://x.cdninstagram.com/%d.jpg' % i, width=40, height=50, format='jpg', data=picture(40, 50)) for i in (1, 2, 3)]))
        # c028: the photos come unmarked; "Selecionar tudo" marks them all
        self.assertEqual(page.ig_save.text(), 'Baixar'); self.assertFalse(page.ig_save.isEnabled())
        self.assertFalse(any(tile.isChecked() for tile in page.tiles))
        page.select_kind('all'); self.assertEqual(page.ig_save.text(), 'Baixar 3 imagens')
        page.tiles[1].setChecked(False); self.assertEqual(page.ig_save.text(), 'Baixar 2 imagens')
        self.assertFalse(page.ig_copy.isEnabled())
        page.save_instagram(); token = next(iter(page.pending)); self.wait(page, token)
        names = sorted(p.name for p in page.folder().iterdir())
        self.assertEqual(names, ['fulano – post C1abcDEF_gh – 1.jpg', 'fulano – post C1abcDEF_gh – 3.jpg'])
        self.assertEqual(w.store.history_count('image'), 2)
        turn = getattr(getattr(page, 'chat', None), 'turn', None)
        if turn is not None:   # c029: in the conversation Horizon answers under the photos, the folder's name is the link
            self.assertEqual(turn.saved_label.text(), '2 imagens salvas em Imagens.'); self.assertTrue(page.status_host.isHidden())
        else:
            self.assertIn('2 imagens salvas', page.status.text()); self.assertTrue(page.status_folder.isVisible() or not page.isVisible())

    def test_carousel_with_a_video_saves_photos_in_images_and_video_in_downloads(self):
        w = self.window(); page = w.images_page
        post = dict(source='instagram', url='https://www.instagram.com/p/C1abcDEF_gh/', id='C1abcDEF_gh', author='fulano', title='t',
                    images=[dict(index=1, kind='image', url='https://x.cdninstagram.com/1.jpg', width=40, height=50, format='jpg', data=picture(40, 50)),
                            dict(index=2, kind='video', url='https://x.cdninstagram.com/2.mp4', width=40, height=50, format='jpg', data=picture(40, 50)),
                            dict(index=3, kind='image', url='https://x.cdninstagram.com/3.jpg', width=40, height=50, format='jpg', data=picture(40, 50))])
        page.show_analysis(post)
        self.assertFalse(page.ig_save.isEnabled())   # c028: nothing marked at first
        page.select_kind('all'); self.assertEqual(page.ig_save.text(), 'Baixar 3 itens')
        page.select_kind('video'); self.assertEqual(page.ig_save.text(), 'Baixar 1 vídeo'); self.assertFalse(page.ig_copy.isEnabled())
        page.select_kind('image'); self.assertEqual(page.ig_save.text(), 'Baixar 2 imagens')
        page.select_kind('none'); self.assertFalse(page.ig_save.isEnabled())
        page.select_kind('all')
        def fake_video(url, folder, stem):
            path = Path(folder) / (stem + '.mp4'); path.write_bytes(b'mp4')
            return dict(path=str(path), width=None, height=1080, format='mp4', video=True, verification=dict(decoded_without_errors=True, video=['h264']))
        with patch.object(images, 'save_video', fake_video):
            page.save_instagram(); self.wait(page, next(iter(page.pending)))
        self.assertEqual(sorted(p.name for p in page.folder().iterdir()), ['fulano – post C1abcDEF_gh – 1.jpg', 'fulano – post C1abcDEF_gh – 3.jpg'])
        self.assertTrue((Path(page.destination()) / 'fulano – post C1abcDEF_gh – 2.mp4').is_file())
        self.assertEqual((w.store.history_count('image'), w.store.history_count('video')), (2, 1))
        turn = getattr(getattr(page, 'chat', None), 'turn', None)
        if turn is not None: self.assertEqual(turn.saved_label.text(), '2 imagens salvas em Imagens. 1 vídeo na pasta de downloads.')   # c029
        else: self.assertIn('1 vídeo salvo na pasta de downloads', page.status.text())

    def test_analysing_shows_only_the_light_on_the_link_bar(self):
        w = self.window(); page = w.images_page; w.navigate('images')
        page.url.setText('https://youtu.be/dQw4w9WgXcQ')
        release = __import__('threading').Event()
        with patch.object(images, 'analyze', lambda url: release.wait(5) and (_ for _ in ()).throw(images.ImageError('NOT_FOUND', 'Imagem não encontrada.'))):
            page.analyze()
            self.assertEqual(page.activity.kind, 'processing'); self.assertFalse(page.status_host.isVisible()); self.assertEqual(page.status.text(), '')
            release.set(); self.wait(page, next(iter(page.pending)))
        self.assertIsNone(page.activity.kind); self.assertEqual(page.status.text(), 'Imagem não encontrada.')
        self.assertIs(page.status_host.parentWidget(), page.hero_hint); self.assertTrue(page.hero)

    def test_options_live_behind_the_gear(self):
        w = self.window(); page = w.images_page
        page.fill_menu(); texts = [a.text() for a in page.menu.actions()]
        self.assertIn('JPG', texts); self.assertIn('Abrir a pasta ao terminar', texts)
        next(a for a in page.menu.actions() if a.text() == 'PNG').trigger(); self.assertEqual(w.store.get('images_format'), 'png')
        next(a for a in page.menu.actions() if a.text() == 'Abrir a pasta ao terminar').trigger(); self.assertTrue(page.open_after())

    def test_youtube_size_choice_and_output_format(self):
        w = self.window(); page = w.images_page
        page.set_output('png'); self.assertEqual(w.store.get('images_format'), 'png')
        page.show_analysis(dict(source='youtube', url='https://www.youtube.com/watch?v=dQw4w9WgXcQ', id='dQw4w9WgXcQ', title='Meu vídeo', author='Canal',
                                sizes=[dict(key='sddefault', label='Alta', url='https://i.ytimg.com/vi/x/sddefault.jpg', width=64, height=48, format='jpg', data=picture(64, 48)),
                                       dict(key='hqdefault', label='Média', url='https://i.ytimg.com/vi/x/hqdefault.jpg', width=48, height=36, format='jpg', data=picture(48, 36))]))
        self.assertEqual(page.size_button.text(), 'Alta · 64×48')
        page.size_menu.actions()[1].trigger(); self.assertEqual(page.current_size()['key'], 'hqdefault'); self.assertEqual(page.size_button.text(), 'Média · 48×36')
        page.save_youtube(); self.wait(page, next(iter(page.pending)))
        saved = list(page.folder().iterdir()); self.assertEqual([p.name for p in saved], ['Meu vídeo – thumbnail.png'])
        self.assertEqual(QImage(str(saved[0])).size().width(), 48)
        page.copy_youtube(); self.assertFalse(QApplication.clipboard().image().isNull())

    def test_history_filter_and_image_redownload_opens_the_images_page(self):
        w = self.window()
        saved = images.save(picture(20, 20), w.images_page.folder(), 'a')
        images.record(w.store, saved, 'https://youtu.be/dQw4w9WgXcQ', 'A', 'B')
        w.navigate('history'); w.history_page.set_kind('video'); self.assertFalse(w.history_page.rows)
        w.history_page.set_kind('image'); self.assertEqual(len(w.history_page.rows), 1)
        with patch.object(w.images_page, 'analyze') as analyze:
            w.redownload_image(w.store.history(1, 0, 'image')[0])
        analyze.assert_called_once(); self.assertIs(w.pages.currentWidget(), w.images_page)
        self.assertEqual(w.images_page.url.text(), 'https://youtu.be/dQw4w9WgXcQ')

    def test_companion_batch_is_saved_in_background_and_reported(self):
        from companion.protocol import validate
        from app.companion_bridge import companion_images
        w = self.window()
        request = validate(dict(v=1, id=uuid.uuid4().hex, created=int(time.time()), command='save_images',
                                url='https://www.instagram.com/p/C1abcDEF_gh/', author='fulano',
                                images=['https://scontent.cdninstagram.com/1.jpg', 'https://scontent.cdninstagram.com/2.jpg']))
        with patch.object(images, 'fetch', lambda url, **kw: picture(30, 30)):
            accepted = companion_images(w, request, dict(connected=True, pending=0))
            self.assertTrue(accepted['ok']); batch = accepted['task_id']
            self.assertEqual(companion_images(w, request, dict(connected=True, pending=0))['task_id'], batch)  # same id → same batch
            for _ in range(400):
                self.app.processEvents()
                if w.images_page.batches[batch]['done']: break
                time.sleep(.01)
        status = validate(dict(v=1, id=uuid.uuid4().hex, created=int(time.time()), command='images_status', task_id=batch))
        result = companion_images(w, status, dict(connected=True, pending=0))
        self.assertEqual((result['done'], result['saved'], result['failed'], result['total']), (True, 2, 0, 2))
        self.assertEqual(w.store.history_count('image'), 2)
        self.assertTrue((w.images_page.folder() / 'fulano – post C1abcDEF_gh – 2.jpg').is_file())
        mixed = validate(dict(request, id=uuid.uuid4().hex, video_indexes=[2]))
        calls = []
        with patch.object(images, 'fetch', lambda url, **kw: picture(30, 30)), \
             patch.object(images, 'save_video', lambda url, folder, stem: calls.append((url, stem)) or (_ for _ in ()).throw(images.ImageError('X', 'x'))):
            batch = companion_images(w, mixed, dict(connected=True, pending=0))['task_id']
            for _ in range(400):
                self.app.processEvents()
                if w.images_page.batches[batch]['done']: break
                time.sleep(.01)
        self.assertEqual(calls, [('https://scontent.cdninstagram.com/2.jpg', 'fulano – post C1abcDEF_gh – 2')])
        self.assertEqual((w.images_page.batches[batch]['saved'], w.images_page.batches[batch]['failed']), (1, 1))
        with self.assertRaises(ValueError): validate(dict(request, id=uuid.uuid4().hex, video_indexes=[3]))


class QueueActions(Base):
    window = Page.window
    def test_clear_all_and_remove_selected_only_when_checked(self):
        w = self.window(); q = w.download_queue
        ids = q.model.add(['https://example.org/%d' % i for i in range(4)], q.policy())
        for identity, status in zip(ids, ('completed', 'failed', 'cancelled', 'pending')): q.model.update(identity, status=status)
        q.refresh()
        self.assertEqual(q.clear_button.text(), 'Limpar tudo'); self.assertTrue(q.remove_button.isHidden())
        q.selected_ids.add(ids[3]); q.update_actions()
        self.assertFalse(q.remove_button.isHidden()); self.assertEqual(q.remove_button.text(), 'Remover selecionados (1)')
        q.selected_ids.clear(); q.update_actions(); self.assertTrue(q.remove_button.isHidden())
        q.clear_button.click()
        self.assertEqual([i['status'] for i in q.model.items], ['pending'])


class Protocol(unittest.TestCase):
    def message(self, **values):
        return dict(v=1, id=uuid.uuid4().hex, created=int(time.time()), **values)

    def test_save_images_accepts_only_instagram_cdn_addresses(self):
        from companion.protocol import validate
        good = self.message(command='save_images', url='https://www.instagram.com/p/C1abcDEF_gh/', images=['https://scontent.cdninstagram.com/a.jpg'])
        self.assertEqual(validate(good)['images'], good['images'])
        for images_value in ([], ['https://evil.example/a.jpg'], ['http://scontent.cdninstagram.com/a.jpg'], ['https://x.cdninstagram.com/a.jpg'] * 21, 'x'):
            with self.assertRaises(ValueError): validate(dict(good, images=images_value))
        with self.assertRaises(ValueError): validate(dict(good, author='a b'))
        with self.assertRaises(ValueError): validate(self.message(command='enqueue', url='https://youtu.be/dQw4w9WgXcQ', images=good['images']))
        with self.assertRaises(ValueError): validate(self.message(command='images_status', task_id='x'))
        self.assertTrue(validate(self.message(command='images_reveal', task_id=uuid.uuid4().hex)))

    def test_extension_knows_the_new_commands(self):
        background = (ROOT / 'companion/extension/background.js').read_text(encoding='utf-8')
        for command in ('save_images', 'images_status', 'images_reveal'): self.assertIn("'" + command + "'", background)
        popup = (ROOT / 'companion/extension/popup.js').read_text(encoding='utf-8')
        self.assertIn("world:'MAIN',func:collectPostMedia", popup); self.assertIn("credentials:'include'", popup)
        self.assertNotIn('document.cookie', popup)
        manifest = json.loads((ROOT / 'companion/extension/manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['version'], '1.0.6'); self.assertNotIn('host_permissions', manifest)
        bridge = (ROOT / 'app/companion_bridge.py').read_text(encoding='utf-8'); self.assertIn("'images']", bridge)


if __name__ == '__main__':
    unittest.main()
