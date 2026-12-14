import lzma
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import base64
import unittest
from unittest.mock import patch
import zlib

from vieneu_reader.importers import epub as epub_module
from vieneu_reader.importers.epub import import_epub
from vieneu_reader.importers.errors import CorruptBookError
from vieneu_reader.importers.epub_presentation import (
    load_epub_assets,
    load_epub_presentation,
)

from tests.importers.epub_fixture import make_epub, make_epub_with_contents, make_png


class EpubImportTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_import_records_what_each_block_is_and_how_it_was_cut(self):
        long_paragraph = "Câu văn này khá dài và được lặp lại nhiều lần để vượt cửa sổ đọc. " * 5
        chapter = f"""<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Chương mở đầu</h1>
        <p>{long_paragraph}</p>
        <ul><li>Táo chín.</li><li>Cam ngọt.</li></ul>
        <blockquote>Lời trích dẫn xưa.</blockquote>
        <figure><figcaption>Chú thích một tấm hình.</figcaption></figure>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
        )

        book = import_epub(path)

        segments = book.chapters[0].segments
        self.assertEqual(
            [segment.kind for segment in segments],
            [
                "heading",
                "paragraph",
                "paragraph",
                "list_item",
                "list_item",
                "quote",
                "caption",
            ],
        )
        self.assertEqual(
            [segment.joint for segment in segments],
            ["block", "block", "split", "block", "block", "block", "block"],
        )

    def test_a_quote_of_several_paragraphs_is_read_as_several_quote_blocks(self):
        # Flattened, the boxed note's title ran into its first sentence
        # with no rest (owner, 14/12). A one-block quote stays one block.
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1>
        <blockquote><p class="title">LƯU Ý · TỦ SÁCH KHỞI ĐẦU VỀ UX</p>
        <p><em>Nếu muốn đọc thêm, hãy xem Hình 2.8.</em></p></blockquote>
        <p>Đoạn sau hình.</p>
        <div><img src="images/diagram.png" alt="Kệ sách"/></div>
        <blockquote>Lời trích dẫn xưa.</blockquote>
        <blockquote><p>Có chữ <em>rời</em></p> lẫn giữa <p>hai đoạn.</p></blockquote>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            image_entries={"images/diagram.png": (make_png(320, 200), "image/png")},
        )

        book = import_epub(path)
        segments = book.chapters[0].segments

        self.assertEqual(
            [(segment.kind, segment.text) for segment in segments],
            [
                ("heading", "Một"),
                ("quote", "LƯU Ý · TỦ SÁCH KHỞI ĐẦU VỀ UX"),
                ("quote", "Nếu muốn đọc thêm, hãy xem Hình 2.8."),
                ("paragraph", "Đoạn sau hình."),
                ("quote", "Lời trích dẫn xưa."),
                ("quote", "Có chữ rời lẫn giữa hai đoạn."),
            ],
        )
        # The presentation walks the same blocks: the picture still belongs
        # to the paragraph before it.
        figure, = load_epub_presentation(path, book).chapters[0].figures
        self.assertEqual(figure.anchor_segment_id, segments[3].id)

    def test_import_follows_spine_and_excludes_nonreading_content(self):
        path = make_epub(self.root, spine=("chapter-2", "chapter-1"))

        book = import_epub(path)

        self.assertEqual(book.title, "Sách thử nghiệm")
        self.assertEqual(book.source_format, "epub")
        self.assertEqual([chapter.title for chapter in book.chapters], ["Hai", "Một"])
        spoken = " ".join(
            segment.text
            for chapter in book.chapters
            for segment in chapter.segments
        )
        self.assertIn("Nội dung chương hai.", spoken)
        self.assertNotIn("window.alert", spoken)
        self.assertNotIn("display: block", spoken)
        self.assertNotIn("Nội dung ẩn", spoken)
        self.assertNotIn("Cũng bị ẩn", spoken)

    def test_import_preserves_visible_text_outside_semantic_reading_tags(self):
        chapter = """<?xml version="1.0" encoding="utf-8"?>
        <html xmlns="http://www.w3.org/1999/xhtml">
          <head><title>Không đọc tiêu đề HTML</title></head>
          <body>
            Mở đầu trực tiếp.
            <div>Đoạn nằm trực tiếp trong div.</div>
            <p>Đoạn nằm trong thẻ p.</p>
            Đoạn kết trực tiếp.
          </body>
        </html>
        """
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
        )

        book = import_epub(path)

        spoken = " ".join(
            segment.text
            for chapter in book.chapters
            for segment in chapter.segments
        )
        self.assertIn("Mở đầu trực tiếp.", spoken)
        self.assertIn("Đoạn nằm trực tiếp trong div.", spoken)
        self.assertIn("Đoạn nằm trong thẻ p.", spoken)
        self.assertIn("Đoạn kết trực tiếp.", spoken)
        self.assertNotIn("Không đọc tiêu đề HTML", spoken)

    def test_repeated_import_has_identical_domain_identity(self):
        path = make_epub(self.root)

        first = import_epub(path)
        second = import_epub(path)

        self.assertEqual(first, second)
        self.assertEqual(len(first.id), 64)
        self.assertTrue(all(len(chapter.id) == 64 for chapter in first.chapters))
        self.assertTrue(
            all(
                len(segment.id) == 64
                for chapter in first.chapters
                for segment in chapter.segments
            )
        )

    def test_import_preserves_text_and_anchors_meaningful_figures_in_reading_order(self):
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1>
        <p>Đoạn trước hình.</p>
        <div><img src="images/diagram.png" alt="Sơ đồ luồng đọc sách"/></div>
        <p>Đoạn giữa hai hình.</p>
        <div><img src="images/diagram.png" alt="Sơ đồ luồng đọc sách"/></div>
        <p>Đoạn sau hình.</p>
        <div><img src="images/dot.png" alt="Image"/></div>
        <div><img src="images/empty.png" alt=""/></div>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            image_entries={
                "images/diagram.png": (make_png(320, 200), "image/png"),
                "images/dot.png": (make_png(10, 10), "image/png"),
                "images/empty.png": (make_png(320, 200), "image/png"),
            },
        )

        book = import_epub(path)
        imported = book.chapters[0]
        original_segments = imported.segments
        presentation = load_epub_presentation(path, book)
        figures = presentation.chapters[0].figures

        self.assertEqual(
            [segment.text for segment in imported.segments],
            ["Một", "Đoạn trước hình.", "Đoạn giữa hai hình.", "Đoạn sau hình."],
        )
        self.assertIs(imported.segments, original_segments)
        self.assertEqual(len(figures), 2)
        first, second = figures
        self.assertEqual((first.number, second.number), (1, 2))
        self.assertEqual(first.asset_path, "OEBPS/images/diagram.png")
        self.assertEqual(first.media_type, "image/png")
        self.assertEqual((first.width, first.height), (320, 200))
        self.assertEqual(first.alt_text, "Sơ đồ luồng đọc sách")
        self.assertFalse(first.alt_is_generic)
        self.assertEqual(first.placement, "after")
        self.assertEqual(first.anchor_segment_id, imported.segments[1].id)
        self.assertEqual(second.anchor_segment_id, imported.segments[2].id)
        self.assertNotEqual(first.id, second.id)

    def test_footnotes_are_carried_with_the_sentence_that_references_them(self):
        """A note has to know WHERE it belongs, not just that it exists.

        The endnote itself lives at the back of the book; the number lives
        mid-paragraph. Read as it is stored, the voice says "sáu" in the
        middle of a clause and the note arrives eighty pages later. So the
        offset of the number in the STORED text is what is extracted here -
        the position the reading later uses to finish the sentence first.
        """

        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"
        xmlns:epub="http://www.idpf.org/2007/ops"><body>
        <h1>Một</h1>
        <p>Nên đọc thứ gì tiếp theo<a class="noteref" epub:type="noteref"
        id="ref-6" href="chu-thich.xhtml#note-6">6</a> - dù bị ép đọc.</p>
        </body></html>"""
        notes = """<html xmlns="http://www.w3.org/1999/xhtml"
        xmlns:epub="http://www.idpf.org/2007/ops"><body>
        <section epub:type="endnotes"><ol>
        <li id="note-6" epub:type="endnote"><p><strong>6.</strong> Benoit
        Mandelbrot nhớ về giai đoạn ấy.</p><a class="backlink"
        href="chapter-1.xhtml#ref-6">\u21a9</a></li>
        </ol></section></body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            extra_members={"OEBPS/chu-thich.xhtml": notes.encode("utf-8")},
        )

        book = import_epub(path)
        segment = book.chapters[0].segments[1]
        found = load_epub_presentation(path, book).chapters[0].notes

        self.assertEqual(len(found), 1)
        note = found[0]
        self.assertEqual(note.label, "6")
        self.assertEqual(note.anchor_segment_id, segment.id)
        # The offset points at the number inside the text as STORED - the
        # one contract everything downstream leans on.
        self.assertEqual(
            segment.text[note.offset:note.offset + note.length], "6"
        )
        # Its own number and its way home are furniture for the eye.
        self.assertEqual(note.text, "Benoit Mandelbrot nhớ về giai đoạn ấy.")

    def test_a_notes_own_backlink_is_not_read_as_another_reference(self):
        """The link home looks exactly like a reference, and is not one.

        It is a numbered link between the same two files. Treated as a
        reference it would attach the note to itself, inside the endnotes
        chapter, and the reading would say it twice.
        """

        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"
        xmlns:epub="http://www.idpf.org/2007/ops"><body>
        <h1>Một</h1>
        <p>Có chú thích<a epub:type="noteref" id="ref-1"
        href="chapter-2.xhtml#note-1">1</a>.</p>
        </body></html>"""
        notes = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Chú thích</h1>
        <p id="note-1"><a href="chapter-1.xhtml#ref-1"><sup>1</sup></a>
        Lời chú thích.</p>
        </body></html>"""
        path = make_epub(
            self.root,
            chapter_overrides={"chapter-1": chapter, "chapter-2": notes},
        )

        book = import_epub(path)
        presentation = load_epub_presentation(path, book)

        self.assertEqual(len(presentation.chapters[0].notes), 1)
        self.assertEqual(presentation.chapters[0].notes[0].text, "Lời chú thích.")
        # The endnotes chapter itself carries no references of its own.
        self.assertEqual(presentation.chapters[1].notes, ())

    def test_an_older_book_marks_its_references_with_a_superscript_link(self):
        # No `epub:type` anywhere: the shape says it instead - a bare number
        # set as a superscript that links somewhere.
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1>
        <p>Một câu<sup><a href="ghi-chu.xhtml#fn1">1</a></sup> có chú.</p>
        </body></html>"""
        notes = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <p id="fn1">1. Chú thích kiểu cũ.</p>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            extra_members={"OEBPS/ghi-chu.xhtml": notes.encode("utf-8")},
        )

        book = import_epub(path)
        found = load_epub_presentation(path, book).chapters[0].notes

        self.assertEqual([note.text for note in found], ["Chú thích kiểu cũ."])

    def test_a_number_inside_the_link_is_found_and_two_in_one_paragraph_line_up(self):
        """`<a><sup>6</sup></a>` - the commonest EPUB 3 shape of all.

        Read as the anchor's own text the number comes back empty, and then
        two things go wrong at once and neither shows: the digit stays in
        the sentence for the voice to read, and every LATER reference in the
        paragraph points one character short of its own number - at the
        space beside it. Both are silent, because the text still rebuilds to
        exactly what was stored.
        """

        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"
        xmlns:epub="http://www.idpf.org/2007/ops"><body>
        <h1>Một</h1>
        <p>Câu đầu<a epub:type="noteref" id="ref-1"
        href="ghi-chu.xhtml#note-1"><sup>1</sup></a> rồi câu sau<a
        epub:type="noteref" id="ref-2"
        href="ghi-chu.xhtml#note-2"><sup>2</sup></a>.</p>
        </body></html>"""
        notes = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <p id="note-1">1. Chú thích một.</p>
        <p id="note-2">2. 10 năm sau, chú thích hai.</p>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            extra_members={"OEBPS/ghi-chu.xhtml": notes.encode("utf-8")},
        )

        book = import_epub(path)
        segment = book.chapters[0].segments[1]
        found = load_epub_presentation(path, book).chapters[0].notes

        self.assertEqual(len(found), 2)
        for note in found:
            # Each offset slices its OWN number out of the stored text.
            self.assertEqual(
                segment.text[note.offset:note.offset + note.length], note.label
            )
        self.assertEqual([note.label for note in found], ["1", "2"])
        # And a note that opens with a number of its own keeps it: stripping
        # "1" off "10 năm sau" would leave "0 năm sau".
        self.assertEqual(found[1].text, "10 năm sau, chú thích hai.")

    def test_a_reference_that_points_at_the_number_still_finds_the_note(self):
        """Half the library points at the little number, not at the note.

        `<p class="footnote"><a id="fn1a">1</a> iPhone ra mắt…` - the id is
        on the marker INSIDE the paragraph. Read literally, the note comes
        back as "1", the number is then stripped off as its own label, and
        what is left is nothing: fifty-eight notes in one of the owner's
        books resolved to empty and were silently dropped.
        """

        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1>
        <p>Một câu<sup><a id="fn1" href="ghi-chu.xhtml#fn1a">1</a></sup>.</p>
        </body></html>"""
        notes = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <p class="footnote"><a id="fn1a" href="chapter-1.xhtml#fn1"><sup>1</sup></a>
        iPhone ra mắt tháng 6 năm 2007.</p>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            extra_members={"OEBPS/ghi-chu.xhtml": notes.encode("utf-8")},
        )

        book = import_epub(path)
        found = load_epub_presentation(path, book).chapters[0].notes

        self.assertEqual(
            [note.text for note in found], ["iPhone ra mắt tháng 6 năm 2007."]
        )

    def test_a_reference_pointing_nowhere_is_dropped_rather_than_guessed(self):
        # A note read after the wrong sentence is worse than one not read:
        # the listener trusts what they hear to belong where they heard it.
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"
        xmlns:epub="http://www.idpf.org/2007/ops"><body>
        <h1>Một</h1>
        <p>Câu đầu<a epub:type="noteref" href="khong-co.xhtml#note-1">1</a>.</p>
        <p>Câu sau<a epub:type="noteref" id="ref-2"
        href="chu-thich.xhtml#note-2">2</a>.</p>
        </body></html>"""
        notes = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <p id="note-2">2. Chú thích thứ hai.</p>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            extra_members={"OEBPS/chu-thich.xhtml": notes.encode("utf-8")},
        )

        book = import_epub(path)
        found = load_epub_presentation(path, book).chapters[0].notes

        # The missing one leaves a hole; the one after it keeps ITS place.
        self.assertEqual([note.label for note in found], ["2"])
        self.assertEqual(found[0].text, "Chú thích thứ hai.")
        self.assertEqual(
            found[0].anchor_segment_id, book.chapters[0].segments[2].id
        )

    def test_figure_at_chapter_start_anchors_before_first_text_segment(self):
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <img src="images/cover.png" alt="Minh họa mở đầu"/>
        <h1>Một</h1><p>Nội dung.</p>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            image_entries={
                "images/cover.png": (make_png(300, 180), "image/png"),
            },
        )

        book = import_epub(path)
        chapter_model = book.chapters[0]
        figures = load_epub_presentation(path, book).chapters[0].figures

        self.assertEqual(len(figures), 1)
        figure = figures[0]
        self.assertEqual(figure.placement, "before")
        self.assertEqual(figure.anchor_segment_id, chapter_model.segments[0].id)

    def test_a_captioned_figure_carries_the_books_own_label(self):
        """The book names its figures; the reader must not name them again.

        Four shapes seen in the owner's library: a figcaption after the
        picture, a figcaption above it, a plain paragraph opening with the
        label right after the picture (books without <figure>), and a
        picture whose only label is in its alt. Only the first three have a
        caption segment; all four have the book's label. A picture with a
        nameless alt and no caption has neither.
        """
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1>
        <p>Đoạn mở (xem Hình 1.1).</p>
        <figure><img src="images/a.png" alt="Hình 1.1. Sơ đồ đầu."/>
        <figcaption>Hình 1.1. Sơ đồ đầu.</figcaption></figure>
        <p>Đoạn giữa.</p>
        <figure><figcaption>Hình 1.2 – Ảnh phía trên chú thích.</figcaption>
        <img src="images/b.png" alt="Ảnh"/></figure>
        <p>Đoạn ba.</p>
        <img src="images/c.png" alt="Sơ đồ ba"/>
        <p>Hình 1.3: Chú thích là một đoạn thường.</p>
        <p>Đoạn bốn.</p>
        <img src="images/d.png" alt="Figure 4 - Only the alt names it"/>
        <p>Đoạn năm.</p>
        <img src="images/e.png" alt="Một tấm ảnh không số"/>
        <p>Đoạn cuối. Hình 1.3 cho thấy điều đó.</p>
        </body></html>"""
        images = {
            f"images/{name}.png": (make_png(320, 200), "image/png")
            for name in "abcde"
        }
        path = make_epub(
            self.root, spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter}, image_entries=images,
        )

        book = import_epub(path)
        segments = book.chapters[0].segments
        by_text = {segment.text: segment for segment in segments}
        figures = load_epub_presentation(path, book).chapters[0].figures

        self.assertEqual(len(figures), 5)
        a, b, c, d, e = figures
        self.assertEqual(a.label, "Hình 1.1")
        self.assertEqual(a.caption_segment_id, by_text["Hình 1.1. Sơ đồ đầu."].id)
        self.assertEqual(b.label, "Hình 1.2")
        self.assertEqual(
            b.caption_segment_id,
            by_text["Hình 1.2 – Ảnh phía trên chú thích."].id,
        )
        self.assertEqual(c.label, "Hình 1.3")
        self.assertEqual(
            c.caption_segment_id,
            by_text["Hình 1.3: Chú thích là một đoạn thường."].id,
        )
        self.assertEqual(d.label, "Figure 4")
        self.assertIsNone(d.caption_segment_id)
        self.assertIsNone(e.label)
        self.assertIsNone(e.caption_segment_id)
        # The prose that merely MENTIONS a figure is never taken for its
        # caption, and "Hình ảnh" without a number is not a label.
        self.assertEqual(
            [f.caption_segment_id for f in figures].count(
                by_text["Đoạn cuối. Hình 1.3 cho thấy điều đó."].id
            ),
            0,
        )

    def test_a_translated_copy_after_the_caption_is_kept_and_marked_as_a_duplicate(self):
        """The structure the owner's translated books actually have: the
        original <figure> with its figcaption, then a `bs-localized-image`
        block holding the Vietnamese copy and an annotation paragraph. The
        copy is not adjacent to the original (the caption sits between), so
        the companion rule does not replace it - and must not: the owner
        wants both on the page. It is kept, marked as a duplicate, and
        inherits the caption and label. A different figure right after a
        caption is NOT a duplicate, whatever its alt says.
        """
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1>
        <p>Đoạn đầu.</p>
        <figure><img src="images/a.png" alt="Hình 1.3. Sơ đồ."/>
        <figcaption>Hình 1.3. Sơ đồ.</figcaption></figure>
        <div class="bs-localized-image-block"><img class="bs-localized-image"
          src="images/a-vi.png" alt="Hình 1.3 đã Việt hóa."/>
        <p class="bs-image-annotation">Chú giải ảnh: Sơ đồ cho thấy ba lớp.</p></div>
        <figure><img src="images/b.png" alt="Hình 1.3. Sơ đồ."/>
        <figcaption>Hình 1.4. Một hình khác, alt sao chép nhầm.</figcaption></figure>
        <p>Đoạn cuối.</p>
        </body></html>"""
        path = make_epub(
            self.root, spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            image_entries={
                f"images/{name}.png": (make_png(320, 200), "image/png")
                for name in ("a", "a-vi", "b")
            },
        )

        book = import_epub(path)
        by_text = {s.text: s for s in book.chapters[0].segments}
        figures = load_epub_presentation(path, book).chapters[0].figures

        self.assertEqual(len(figures), 3)
        original, copy, other = figures
        self.assertIsNone(original.duplicate_of)
        self.assertEqual(copy.duplicate_of, original.id)
        self.assertEqual(copy.label, "Hình 1.3")
        self.assertEqual(copy.caption_segment_id, by_text["Hình 1.3. Sơ đồ."].id)
        self.assertEqual(copy.asset_path, "OEBPS/images/a-vi.png")
        # Same alt as the original, but a real figure of its own.
        self.assertIsNone(other.duplicate_of)
        self.assertEqual(other.label, "Hình 1.4")

    def test_two_companion_pairs_with_an_annotation_between_are_two_figures(self):
        """Krug's layout, two figures in a row: original, copy, annotation,
        original, copy, annotation. A copy repeats the ORIGINAL right before
        it; the second original is class-free and so never a copy of the
        first pair. Found by the audit, 05/09, as a false duplicate that
        would have silenced a real figure's cue.
        """
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1>
        <p>Đoạn đầu.</p>
        <div class="image"><img src="images/a.png" alt="Image"/></div>
        <div class="bs-image-localized-block">
          <div class="image bs-image-companion"><img src="images/a-vi.png" alt="Truyện tranh, khung một"/></div>
          <p class="bs-image-annotation">Chú giải ảnh: khung một.</p>
        </div>
        <div class="image"><img src="images/b.png" alt="Image"/></div>
        <div class="bs-image-localized-block">
          <div class="image bs-image-companion"><img src="images/b-vi.png" alt="Truyện tranh, khung hai"/></div>
          <p class="bs-image-annotation">Chú giải ảnh: khung hai.</p>
        </div>
        <p>Đoạn cuối.</p>
        </body></html>"""
        path = make_epub(
            self.root, spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            image_entries={
                f"images/{name}.png": (make_png(320, 200), "image/png")
                for name in ("a", "a-vi", "b", "b-vi")
            },
        )
        book = import_epub(path)
        figures = load_epub_presentation(path, book).chapters[0].figures

        self.assertEqual(
            [f.asset_path.rsplit("/", 1)[1] for f in figures],
            ["a.png", "a-vi.png", "b.png", "b-vi.png"],
        )
        a, a_vi, b, b_vi = figures
        # Each copy repeats ITS original; the second original is not a copy
        # of the first copy, whatever sits between them.
        self.assertEqual([f.duplicate_of for f in figures], [None, a.id, None, b.id])

    def test_a_label_only_paragraph_above_the_picture_is_its_caption(self):
        """"Minh họa 11" on its own line above the picture (Thiên Nga Đen)."""
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1>
        <p>Minh họa 11 cho thấy đường cong rủi ro mà tác giả bàn ở trên.</p>
        <p>Minh họa 11</p>
        <img src="images/a.png" alt="Image"/>
        <p>Đoạn sau.</p>
        </body></html>"""
        path = make_epub(
            self.root, spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            image_entries={"images/a.png": (make_png(320, 200), "image/png")},
        )
        book = import_epub(path)
        by_text = {s.text: s for s in book.chapters[0].segments}
        figure, = load_epub_presentation(path, book).chapters[0].figures

        self.assertEqual(figure.label, "Minh họa 11")
        self.assertEqual(figure.caption_segment_id, by_text["Minh họa 11"].id)

    def test_generic_alt_is_kept_for_large_images_but_tiny_generic_art_is_suppressed(self):
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1>
        <img src="images/large.png" alt="Image"/>
        <img src="images/tiny.png" alt="Hình"/>
        <p>Nội dung.</p>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            image_entries={
                "images/large.png": (make_png(300, 180), "image/png"),
                "images/tiny.png": (make_png(10, 10), "image/png"),
            },
        )

        book = import_epub(path)
        figures = load_epub_presentation(path, book).chapters[0].figures

        self.assertEqual(len(figures), 1)
        self.assertEqual(figures[0].alt_text, "Image")
        self.assertTrue(figures[0].alt_is_generic)

    def test_load_epub_assets_returns_requested_managed_bytes_without_extraction(self):
        payload = make_png(320, 200)
        path = make_epub(
            self.root,
            image_entries={"images/diagram.png": (payload, "image/png")},
        )

        loaded = load_epub_assets(path, ("OEBPS/images/diagram.png",))

        self.assertEqual(loaded, {"OEBPS/images/diagram.png": payload})
        self.assertFalse((self.root / "diagram.png").exists())

    def test_load_epub_assets_rejects_unsafe_member_names(self):
        path = make_epub(self.root)

        with self.assertRaisesRegex(CorruptBookError, "không an toàn"):
            load_epub_assets(path, ("../outside.png",))

    def test_an_adjacent_localized_companion_is_kept_beside_its_original_as_a_duplicate(self):
        """Krug's layout. The companion used to replace the original on the
        page; now every translated copy is treated alike - shown after its
        original, numbered with it, announced never."""
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1>
        <div class="image"><img src="images/original.png" alt="Image"/></div>
        <div class="bs-image-localized-block">
          <div class="image bs-image-companion">
            <img src="images/localized.png" alt="Sơ đồ tiếng Việt"/>
          </div>
          <p class="bs-image-annotation">Chú giải ảnh bằng tiếng Việt.</p>
        </div>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            image_entries={
                "images/original.png": (make_png(320, 200), "image/png"),
                "images/localized.png": (make_png(320, 200), "image/png"),
            },
        )
        book = import_epub(path)

        figures = load_epub_presentation(path, book).chapters[0].figures

        self.assertEqual(
            [f.asset_path for f in figures],
            ["OEBPS/images/original.png", "OEBPS/images/localized.png"],
        )
        self.assertIsNone(figures[0].duplicate_of)
        self.assertEqual(figures[1].duplicate_of, figures[0].id)
        self.assertEqual(figures[1].alt_text, "Sơ đồ tiếng Việt")

    def test_repeated_spine_member_gets_distinct_chapter_scoped_occurrences(self):
        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1><p>Nội dung.</p>
        <img src="images/diagram.png" alt="Sơ đồ"/>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1", "chapter-1"),
            chapter_overrides={"chapter-1": chapter},
            image_entries={
                "images/diagram.png": (make_png(320, 200), "image/png"),
            },
        )
        book = import_epub(path)

        presentation = load_epub_presentation(path, book)
        first = presentation.chapters[0].figures[0]
        second = presentation.chapters[1].figures[0]

        self.assertEqual((first.number, second.number), (1, 2))
        self.assertNotEqual(first.id, second.id)
        self.assertNotEqual(first.chapter_id, second.chapter_id)

    def test_overlay_fails_closed_when_stored_segment_text_no_longer_matches(self):
        path = make_epub(self.root)
        book = import_epub(path)
        chapter = book.chapters[0]
        changed = replace(
            book,
            chapters=(
                replace(
                    chapter,
                    segments=(
                        replace(chapter.segments[0], text="Đã thay đổi"),
                        *chapter.segments[1:],
                    ),
                ),
                *book.chapters[1:],
            ),
        )

        with self.assertRaisesRegex(CorruptBookError, "khớp"):
            load_epub_presentation(path, changed)

    def test_jpeg_dimensions_filter_tiny_generic_art_without_decoding(self):
        def jpeg_header(width: int, height: int) -> bytes:
            components = b"\x03\x01\x11\x00\x02\x11\x00\x03\x11\x00"
            return (
                b"\xff\xd8\xff\xc0\x00\x11\x08"
                + height.to_bytes(2, "big")
                + width.to_bytes(2, "big")
                + components
                + b"\xff\xd9"
            )

        chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1><img src="images/tiny.jpg" alt="Image"/>
        <img src="images/large.jpg" alt="Image"/><p>Nội dung.</p>
        </body></html>"""
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
            image_entries={
                "images/tiny.jpg": (jpeg_header(10, 10), "image/jpeg"),
                "images/large.jpg": (jpeg_header(640, 480), "image/jpeg"),
            },
        )
        book = import_epub(path)

        figures = load_epub_presentation(path, book).chapters[0].figures

        self.assertEqual(len(figures), 1)
        self.assertEqual((figures[0].width, figures[0].height), (640, 480))

    def test_invalid_zip_is_reported_as_a_corrupt_book(self):
        path = self.root / "broken.epub"
        path.write_bytes(b"not a zip archive")

        with self.assertRaisesRegex(CorruptBookError, "EPUB"):
            import_epub(path)

    def test_deflate_decoder_failure_is_reported_as_a_corrupt_book(self):
        path = make_epub(self.root, name="corrupt-deflate.epub")

        with patch.object(
            epub_module.ZipFile,
            "read",
            side_effect=zlib.error("invalid compressed data"),
        ):
            with self.assertRaisesRegex(CorruptBookError, "EPUB"):
                import_epub(path)

    def test_lzma_decoder_failure_is_reported_as_a_corrupt_book(self):
        path = make_epub(self.root, name="corrupt-lzma.epub")

        with patch.object(
            epub_module.ZipFile,
            "read",
            side_effect=lzma.LZMAError("corrupt input data"),
        ):
            with self.assertRaisesRegex(CorruptBookError, "EPUB"):
                import_epub(path)

    def test_archive_entry_cannot_escape_the_epub_root(self):
        path = make_epub(self.root, unsafe_entry="../outside.txt")

        with self.assertRaisesRegex(CorruptBookError, "không an toàn"):
            import_epub(path)

        self.assertFalse((self.root / "outside.txt").exists())

    def test_manifest_href_cannot_escape_the_package_root(self):
        path = make_epub(self.root, unsafe_href="../../outside.xhtml")

        with self.assertRaisesRegex(CorruptBookError, "không an toàn"):
            import_epub(path)

    def test_epub_without_readable_spine_content_is_rejected(self):
        path = make_epub(self.root, empty_chapters=True)

        with self.assertRaisesRegex(CorruptBookError, "nội dung đọc"):
            import_epub(path)

    def test_member_size_limit_rejects_oversized_content_before_parsing(self):
        path = make_epub(self.root)

        with patch("vieneu_reader.importers.epub.MAX_MEMBER_BYTES", 64):
            with self.assertRaisesRegex(CorruptBookError, "vượt giới hạn"):
                import_epub(path)

    def test_total_size_limit_rejects_an_oversized_archive(self):
        path = make_epub(self.root)

        with patch("vieneu_reader.importers.epub.MAX_ARCHIVE_BYTES", 256):
            with self.assertRaisesRegex(CorruptBookError, "vượt giới hạn"):
                import_epub(path)

    def test_member_count_limit_rejects_archive_metadata_flood(self):
        path = make_epub(self.root)

        with (
            patch(
                "vieneu_reader.importers.epub.MAX_ARCHIVE_MEMBERS",
                2,
            ),
            patch(
                "vieneu_reader.importers.epub.ZipFile",
                side_effect=AssertionError("ZipFile opened before member preflight"),
            ),
        ):
            with self.assertRaisesRegex(CorruptBookError, "quá nhiều"):
                import_epub(path)

    def test_forged_eocd_count_cannot_bypass_bounded_directory_scan(self):
        path = make_epub(self.root)
        payload = bytearray(path.read_bytes())
        eocd = payload.rfind(b"PK\x05\x06")
        self.assertGreaterEqual(eocd, 0)
        payload[eocd + 8 : eocd + 10] = (1).to_bytes(2, "little")
        payload[eocd + 10 : eocd + 12] = (1).to_bytes(2, "little")
        path.write_bytes(payload)

        with (
            patch("vieneu_reader.importers.epub.MAX_ARCHIVE_MEMBERS", 2),
            patch(
                "vieneu_reader.importers.epub.ZipFile",
                side_effect=AssertionError("forged count reached ZipFile"),
            ),
        ):
            with self.assertRaisesRegex(CorruptBookError, "quá nhiều"):
                import_epub(path)

    def test_inconsistent_eocd_comment_length_is_rejected_before_zipfile(self):
        path = make_epub(self.root)
        payload = bytearray(path.read_bytes())
        eocd = payload.rfind(b"PK\x05\x06")
        self.assertGreaterEqual(eocd, 0)
        payload[eocd + 20 : eocd + 22] = (1).to_bytes(2, "little")
        path.write_bytes(payload)

        with patch(
            "vieneu_reader.importers.epub.ZipFile",
            side_effect=AssertionError("EOCD preflight was skipped"),
        ):
            with self.assertRaisesRegex(CorruptBookError, "mục lục ZIP"):
                import_epub(path)

    def test_manifest_item_limit_is_checked_before_spine_expansion(self):
        path = make_epub(self.root)

        with patch(
            "vieneu_reader.importers.epub.MAX_MANIFEST_ITEMS",
            1,
            create=True,
        ):
            with self.assertRaisesRegex(CorruptBookError, "manifest"):
                import_epub(path)

    def test_spine_item_limit_rejects_repeated_logical_entries(self):
        path = make_epub(
            self.root,
            spine=("chapter-1", "chapter-1", "chapter-1"),
        )

        with patch(
            "vieneu_reader.importers.epub.MAX_SPINE_ITEMS",
            2,
            create=True,
        ):
            with self.assertRaisesRegex(CorruptBookError, "spine"):
                import_epub(path)

    def test_repeated_spine_member_is_parsed_only_once(self):
        path = make_epub(
            self.root,
            spine=("chapter-1", "chapter-1", "chapter-1"),
        )

        with patch(
            "vieneu_reader.importers.epub._parse_xml",
            wraps=epub_module._parse_xml,
        ) as parse_xml:
            book = import_epub(path)

        chapter_parses = [
            call for call in parse_xml.call_args_list if call.args[1] == "EPUB chapter"
        ]
        self.assertEqual(len(book.chapters), 3)
        self.assertEqual(len(chapter_parses), 1)

    def test_generated_segment_limit_bounds_logical_book_size(self):
        path = make_epub(self.root)

        with patch(
            "vieneu_reader.importers.epub.MAX_BOOK_SEGMENTS",
            1,
            create=True,
        ):
            with self.assertRaisesRegex(CorruptBookError, "quá nhiều đoạn"):
                import_epub(path)

    def test_generated_text_limit_bounds_repeated_spine_content(self):
        path = make_epub(
            self.root,
            spine=("chapter-1", "chapter-1"),
        )

        with patch(
            "vieneu_reader.importers.epub.MAX_BOOK_TEXT_CHARS",
            10,
            create=True,
        ):
            with self.assertRaisesRegex(CorruptBookError, "nội dung đọc quá dài"):
                import_epub(path)

    def test_xml_element_limit_rejects_before_reading_blocks_materialize(self):
        paragraphs = "".join("<p>a</p>" for _ in range(20))
        chapter = (
            '<html xmlns="http://www.w3.org/1999/xhtml"><body>'
            f"{paragraphs}</body></html>"
        )
        path = make_epub(
            self.root,
            chapter_overrides={"chapter-1": chapter},
        )

        with (
            patch(
                "vieneu_reader.importers.epub.MAX_XML_ELEMENTS",
                10,
                create=True,
            ),
            patch(
                "vieneu_reader.importers.epub._reading_blocks",
                side_effect=AssertionError("reading blocks materialized before XML cap"),
            ),
        ):
            with self.assertRaisesRegex(CorruptBookError, "XML quá phức tạp"):
                import_epub(path)

    def test_segment_budget_stops_incremental_block_preparation(self):
        paragraphs = "".join("<p>a</p>" for _ in range(100))
        chapter = (
            '<html xmlns="http://www.w3.org/1999/xhtml"><body>'
            f"{paragraphs}</body></html>"
        )
        path = make_epub(
            self.root,
            chapter_overrides={"chapter-1": chapter},
        )

        with (
            patch("vieneu_reader.importers.epub.MAX_BOOK_SEGMENTS", 1),
            patch(
                "vieneu_reader.importers.epub.split_paragraph",
                wraps=epub_module.split_paragraph,
            ) as split,
        ):
            with self.assertRaisesRegex(CorruptBookError, "quá nhiều đoạn"):
                import_epub(path)

        self.assertEqual(split.call_count, 1)

    def test_metadata_title_length_is_bounded(self):
        path = make_epub(self.root, title="T" * 100)

        with patch(
            "vieneu_reader.importers.epub.MAX_TITLE_CHARS",
            10,
            create=True,
        ):
            with self.assertRaisesRegex(CorruptBookError, "tiêu đề quá dài"):
                import_epub(path)

    def test_a_plain_doctype_is_the_start_of_every_epub3_chapter_not_a_threat(self):
        # 15/09/2026: a real book was refused for the one line its cover
        # page opened with - `<!DOCTYPE html>`, which every EPUB 3 chapter
        # may carry. A doctype declares nothing dangerous on its own; the
        # internal subset does, and that is what the refusal is for.
        chapter = """<?xml version="1.0" encoding="utf-8"?>
        <!DOCTYPE html>
        <html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Bìa</h1><p>Trang bìa có khai báo tài liệu.</p>
        </body></html>"""
        path = make_epub(self.root, chapter_overrides={"chapter-1": chapter})

        document = import_epub(path)

        self.assertEqual(document.chapters[0].title, "Bìa")

    def test_the_xhtml_public_doctype_of_every_epub2_chapter_imports_without_fetching(self):
        # The DTD it names lives on a web server; expat never asks for it,
        # so an EPUB 2 book opens offline, and a doctype pointing anywhere
        # is inert.
        chapter = """<?xml version="1.0" encoding="utf-8"?>
        <!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN"
          "http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">
        <html xmlns="http://www.w3.org/1999/xhtml"><body>
        <h1>Một</h1><p>Chương theo chuẩn cũ.</p>
        </body></html>"""
        path = make_epub(self.root, chapter_overrides={"chapter-1": chapter})

        document = import_epub(path)

        self.assertEqual(document.chapters[0].title, "Một")

    def test_an_internal_subset_is_refused_even_when_it_declares_no_entity(self):
        # The rule is "no internal subset", not "no entity we noticed":
        # the scan refuses at the opening bracket, before reading what is
        # inside.
        chapter = """<?xml version="1.0"?>
        <!DOCTYPE html [<!ATTLIST p lang CDATA "vi">]>
        <html xmlns="http://www.w3.org/1999/xhtml"><body><p>Nội dung.</p></body></html>"""
        path = make_epub(self.root, chapter_overrides={"chapter-1": chapter})

        with self.assertRaisesRegex(CorruptBookError, "XML không an toàn"):
            import_epub(path)

    def test_xml_entity_declarations_are_rejected(self):
        malicious = """<?xml version="1.0"?>
        <!DOCTYPE html [<!ENTITY payload "không an toàn">]>
        <html xmlns="http://www.w3.org/1999/xhtml"><body><p>&payload;</p></body></html>
        """
        path = make_epub(
            self.root,
            chapter_overrides={"chapter-1": malicious},
        )

        with self.assertRaisesRegex(CorruptBookError, "XML không an toàn"):
            import_epub(path)

    def test_utf16_xml_entity_declarations_are_rejected_before_expansion(self):
        xml = '''<?xml version="1.0" encoding="utf-16"?>
                <!DOCTYPE html [<!ENTITY payload "expanded">]>
                <html xmlns="http://www.w3.org/1999/xhtml"><body>
                  <p>&payload;</p>
                </body></html>
                '''
        encodings = {
            "utf-16": xml.encode("utf-16"),
            "utf-16-be": b"\xfe\xff" + xml.encode("utf-16-be"),
        }
        for encoding, malicious in encodings.items():
            with self.subTest(encoding=encoding):
                path = make_epub(
                    self.root,
                    name=f"entity-{encoding}.epub",
                    spine=("chapter-1",),
                    chapter_overrides={"chapter-1": malicious},
                )

                with self.assertRaisesRegex(CorruptBookError, "XML không an toàn"):
                    import_epub(path)

    def test_unknown_xml_encoding_is_reported_as_a_corrupt_book(self):
        chapter = '''<?xml version="1.0" encoding="x-unknown"?>
        <html xmlns="http://www.w3.org/1999/xhtml"><body><p>Nội dung.</p></body></html>
        '''
        path = make_epub(
            self.root,
            spine=("chapter-1",),
            chapter_overrides={"chapter-1": chapter},
        )

        with self.assertRaisesRegex(CorruptBookError, "XML hợp lệ"):
            import_epub(path)

    def test_malformed_manifest_url_is_reported_as_a_corrupt_book(self):
        path = make_epub(self.root, unsafe_href="http://[")

        with self.assertRaisesRegex(CorruptBookError, "đường dẫn"):
            import_epub(path)


if __name__ == "__main__":
    unittest.main()


class CoverTests(unittest.TestCase):
    """The cover is found by the three conventions publishers use, and only
    real image bytes ever reach the shelf."""

    PNG = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
    )

    def _cover(self, root, **extras):
        from vieneu_reader.importers.epub_presentation import load_epub_cover
        return load_epub_cover(make_epub(root, **extras))

    def test_epub3_cover_image_property_wins(self) -> None:
        with TemporaryDirectory() as directory:
            cover = self._cover(
                Path(directory),
                manifest_extra='<item id="art" href="images/front.png" media-type="image/png" properties="cover-image"/>',
                extra_members={"OEBPS/images/front.png": self.PNG},
            )
        self.assertEqual(cover, (self.PNG, "image/png"))

    def test_epub2_meta_cover_names_an_item_or_an_href(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            by_id = self._cover(
                root, name="a.epub",
                metadata_extra='<meta name="cover" content="art"/>',
                manifest_extra='<item id="art" href="images/x.png" media-type="image/png"/>',
                extra_members={"OEBPS/images/x.png": self.PNG},
            )
            by_href = self._cover(
                root, name="b.epub",
                metadata_extra='<meta name="cover" content="images/x.png"/>',
                manifest_extra='<item id="whatever" href="images/x.png" media-type="image/jpg"/>',
                extra_members={"OEBPS/images/x.png": self.PNG},
            )
        self.assertEqual(by_id, (self.PNG, "image/png"))
        # "image/jpg" is normalised, and the PNG bytes then fail the JPEG
        # check: a declared type that lies never ships.
        self.assertIsNone(by_href)

    def test_an_image_called_cover_is_the_fallback(self) -> None:
        with TemporaryDirectory() as directory:
            cover = self._cover(
                Path(directory),
                manifest_extra='<item id="img7" href="images/Cover.png" media-type="image/png"/>',
                extra_members={"OEBPS/images/Cover.png": self.PNG},
            )
        self.assertEqual(cover, (self.PNG, "image/png"))

    def test_no_cover_and_a_non_image_are_none_not_errors(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            none = self._cover(root, name="a.epub")
            not_an_image = self._cover(
                root, name="b.epub",
                manifest_extra='<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>',
                extra_members={"OEBPS/cover.xhtml": b"<html/>"},
            )
            lying_bytes = self._cover(
                root, name="c.epub",
                manifest_extra='<item id="cover" href="c.png" media-type="image/png" properties="cover-image"/>',
                extra_members={"OEBPS/c.png": b"not a png at all"},
            )
        self.assertIsNone(none)
        self.assertIsNone(not_an_image)
        self.assertIsNone(lying_bytes)

    def test_a_print_size_cover_is_shrunk_to_shelf_size(self) -> None:
        from io import BytesIO
        import PIL.Image
        from vieneu_reader.importers.covers import COVER_HEIGHT_PX
        from vieneu_reader.importers.epub_presentation import _jpeg_dimensions
        big = BytesIO()
        PIL.Image.new("RGB", (1300, 2000), (200, 30, 30)).save(big, format="PNG")
        with TemporaryDirectory() as directory:
            cover = self._cover(
                Path(directory),
                manifest_extra='<item id="art" href="big.png" media-type="image/png" properties="cover-image"/>',
                extra_members={"OEBPS/big.png": big.getvalue()},
            )
        payload, media_type = cover
        self.assertEqual(media_type, "image/jpeg")
        self.assertEqual(_jpeg_dimensions(payload)[1], COVER_HEIGHT_PX)
        self.assertLess(len(payload), len(big.getvalue()))



class ContentsTreeTests(unittest.TestCase):
    """The publisher's contents tree, placed on the stored segments (HIG 3.25).

    An overlay, never a recut: the book is cut into chapters and segments
    exactly as it was, and every line of the tree points INTO them."""

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _contents(self, navigation="nav", **kwargs):
        path = make_epub_with_contents(self.root, navigation=navigation, **kwargs)
        book = import_epub(path)
        text = {s.id: s.text for c in book.chapters for s in c.segments}
        presentation = load_epub_presentation(path, book)
        return book, [(e.title, e.level, text[e.segment_id]) for e in presentation.contents]

    def test_each_line_leads_to_its_own_passage(self):
        _book, contents = self._contents()

        self.assertEqual(contents, [
            # The cover has no words: its line is left out, and the line
            # under it moves up to level 1 rather than hang from nothing.
            ("Lời tựa lạc chỗ", 1, "Bờ bên kia"),
            ("Phần Một: Những con đường", 1, "Phần sách"),
            ("Chương 1 Bến sông", 2, "Chương 1"),
            # On the heading itself; on a wrapper around it; on an empty
            # `<a>` before a paragraph's first word.
            ("Con thuyền", 3, "Con thuyền"),
            ("Mái chèo", 4, "Mái chèo"),
            ("Mốc giữa đoạn", 3, "Câu có một mốc đứng trước chữ đầu."),
            # An id the page does not have leads to the top of its chapter.
            ("Mốc không có trên trang", 3, "Chương 1"),
            ("Chương 2 Bờ bên kia", 2, "Bờ bên kia"),
        ])

    def test_an_epub_2_ncx_gives_the_same_tree(self):
        _book, from_nav = self._contents("nav", name="nav.epub")
        _book, from_ncx = self._contents("ncx", name="ncx.epub")

        self.assertEqual(from_ncx, from_nav)

    def test_a_book_without_a_tree_has_no_contents(self):
        _book, contents = self._contents("none")

        self.assertEqual(contents, [])

    def test_a_broken_tree_costs_only_the_contents(self):
        path = make_epub_with_contents(self.root, nav_override="<html><body><nav>")
        book = import_epub(path)

        presentation = load_epub_presentation(path, book)

        self.assertEqual(presentation.contents, ())
        self.assertEqual(len(presentation.chapters), len(book.chapters))

    def test_the_book_is_cut_the_same_with_or_without_its_tree(self):
        """Progress, highlights and the Apple Books pairing are keyed by
        segment id: the tree must not move a single one."""
        with_tree = import_epub(make_epub_with_contents(self.root, name="a.epub"))
        without = import_epub(make_epub_with_contents(self.root, name="b.epub", navigation="none"))

        def cut(book):
            return [
                (chapter.title, [(s.ordinal, s.text, s.kind, s.joint) for s in chapter.segments])
                for chapter in book.chapters
            ]

        self.assertEqual(cut(with_tree), cut(without))


class OrderedListMarkerTests(unittest.TestCase):
    """The number an `<ol>` gives its items (HIG 3, 24/09): the browser drew
    it from the list's structure, so the imported text never had it. It is
    put back as metadata on open - the segments are not touched."""

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _markers(self, body):
        chapter = f'<html xmlns="http://www.w3.org/1999/xhtml"><body>{body}</body></html>'
        path = make_epub(self.root, spine=("chapter-1",), chapter_overrides={"chapter-1": chapter})
        book = import_epub(path)
        presentation = load_epub_presentation(path, book)
        found = {marker.segment_id: marker for c in presentation.chapters for marker in c.markers}
        return [
            (s.text, found[s.id].label, found[s.id].spoken) if s.id in found else (s.text, None, None)
            for c in book.chapters for s in c.segments
        ]

    def test_an_ol_numbers_its_items_and_a_ul_does_not(self):
        self.assertEqual(
            self._markers(
                "<h1>Cách làm</h1>"
                "<ol><li>Chuẩn bị.</li><li>Nấu.</li><li>2. Đã gõ số sẵn.</li></ol>"
                "<ul><li>Muối</li><li>Tiêu</li></ul>"
            ),
            [
                ("Cách làm", None, None),
                ("Chuẩn bị.", "1.", "1"),
                ("Nấu.", "2.", "2"),
                # Typed in: the page and the voice already have its number.
                ("2. Đã gõ số sẵn.", None, None),
                ("Muối", None, None),
                ("Tiêu", None, None),
            ],
        )

    def test_start_type_and_value_are_honoured(self):
        self.assertEqual(
            self._markers(
                '<ol start="5" type="a"><li>Mục e.</li><li value="10">Mục j.</li></ol>'
                '<ol type="I"><li>Một.</li><li>Hai.</li><li>Ba.</li><li>Bốn.</li></ol>'
                '<ol type="i" start="9"><li>Chín.</li></ol>'
                '<ol type="a" start="9"><li>Chữ i.</li></ol>'
            ),
            [
                ("Mục e.", "e.", "e"),
                ("Mục j.", "j.", "j"),
                # A numeral is SAID as its number - "IV" is not a word.
                ("Một.", "I.", "1"),
                ("Hai.", "II.", "2"),
                ("Ba.", "III.", "3"),
                ("Bốn.", "IV.", "4"),
                # "i." alone is both: which one is decided where the type is known.
                ("Chín.", "ix.", "9"),
                ("Chữ i.", "i.", "i"),
            ],
        )

    def test_only_the_first_part_of_a_long_item_is_numbered(self):
        long_item = "Một câu rất dài trong mục đầu tiên của danh sách. " * 8
        rows = self._markers(f"<ol><li>{long_item.strip()}</li><li>Mục hai.</li></ol>")

        labels = [label for _text, label, _spoken in rows]
        self.assertGreater(len(rows), 2)  # the first item was cut for the voice
        self.assertEqual(labels[0], "1.")
        self.assertEqual(labels[1:-1], [None] * (len(rows) - 2))
        self.assertEqual(labels[-1], "2.")


class PrintedContentsTests(unittest.TestCase):
    """A table of contents printed as an ordinary page of links (HIG 5.1,
    25/09) stays on the page and is not read aloud: line after line of
    chapter titles, with nothing to follow along to. Derived on open, like
    the rest of the overlay; the segments are not touched."""

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _unread(self, pages, spine):
        from tests.importers.epub_fixture import make_structured_epub

        path = make_structured_epub(self.root, name="printed.epub", pages=pages, spine=spine, nav=None)
        book = import_epub(path)
        presentation = load_epub_presentation(path, book)
        unread = {segment_id for c in presentation.chapters for segment_id in c.unread}
        return [s.text for c in book.chapters for s in c.segments if s.id in unread]

    def test_a_page_of_links_to_the_book_s_own_chapters_is_not_read(self):
        from tests.importers.epub_fixture import DIVISIONS_PAGES, DIVISIONS_SPINE

        # Its title too: "Mục lục" alone, then silence, announces nothing.
        self.assertEqual(
            self._unread(DIVISIONS_PAGES, DIVISIONS_SPINE),
            ["Mục lục", "Phần Một: Những con đường", "Chương 1. Bến sông"],
        )

    def test_a_printed_list_with_page_numbers_is_still_the_contents(self):
        pages = {
            "toc": ("toc.xhtml", "<h1>Mục lục</h1><ul>"
                                 '<li><a href="ch1.xhtml">Chương 1. Bến sông</a> 7</li>'
                                 '<li><a href="ch2.xhtml">Chương 2. Mùa nước nổi</a> 19</li></ul>'),
            "ch1": ("ch1.xhtml", "<h1>Chương 1</h1><p>Sương còn phủ kín mặt sông.</p>"),
            "ch2": ("ch2.xhtml", "<h1>Chương 2</h1><p>Đêm đó mưa rất to.</p>"),
        }
        self.assertEqual(
            self._unread(pages, ("toc", "ch1", "ch2")),
            ["Mục lục", "Chương 1. Bến sông 7", "Chương 2. Mùa nước nổi 19"],
        )

    def test_a_paragraph_that_points_to_another_chapter_is_read(self):
        pages = {
            "ch1": ("ch1.xhtml", "<h1>Chương 1</h1>"
                                 '<p>Như sẽ kể ở <a href="ch2.xhtml">chương sau</a>, con đường còn dài và nhiều khúc quanh.</p>'
                                 '<p>Xem thêm <a href="ch2.xhtml">Chương 2</a>.</p>'),
            "ch2": ("ch2.xhtml", "<h1>Chương 2</h1><p>Đêm đó mưa rất to.</p>"),
        }
        # The second paragraph is mostly a link, but one line of links in a
        # chapter of prose is not a table of contents.
        self.assertEqual(self._unread(pages, ("ch1", "ch2")), [])

    def test_a_page_of_links_out_of_the_book_is_read(self):
        pages = {
            "refs": ("refs.xhtml", "<h1>Đọc thêm</h1>"
                                   '<p><a href="https://example.org/a">Một bài viết về bến sông</a></p>'
                                   '<p><a href="https://example.org/b">Một bài khác về mùa nước</a></p>'),
            "ch1": ("ch1.xhtml", "<h1>Chương 1</h1><p>Sương còn phủ kín mặt sông.</p>"),
        }
        self.assertEqual(self._unread(pages, ("refs", "ch1")), [])

    def test_links_to_places_on_the_same_page_do_not_make_a_contents(self):
        pages = {
            "ch1": ("ch1.xhtml", "<h1>Chương 1</h1>"
                                 '<p><a href="#s1">Buổi sáng</a></p><p><a href="#s2">Buổi chiều</a></p>'
                                 '<h2 id="s1">Buổi sáng</h2><p>Sương còn phủ kín mặt sông.</p>'
                                 '<h2 id="s2">Buổi chiều</h2><p>Gió đổi hướng.</p>'),
        }
        self.assertEqual(self._unread(pages, ("ch1",)), [])


class ThematicBreakTests(unittest.TestCase):
    """A `<hr/>` has no words, so the importer never made a segment of it and
    the voice read straight through a change of scene (HIG 5.1, 24/09). It is
    kept as metadata on open - on the passage it stands before - and the
    segments are not touched."""

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _after_breaks(self, body):
        chapter = f'<html xmlns="http://www.w3.org/1999/xhtml"><body>{body}</body></html>'
        path = make_epub(self.root, spine=("chapter-1",), chapter_overrides={"chapter-1": chapter})
        book = import_epub(path)
        presentation = load_epub_presentation(path, book)
        breaks = {segment_id for c in presentation.chapters for segment_id in c.breaks}
        return [s.text for c in book.chapters for s in c.segments if s.id in breaks]

    def test_the_passage_after_a_rule_opens_a_new_scene(self):
        self.assertEqual(
            self._after_breaks(
                "<h1>Mùa nước nổi</h1><p>Đêm đó mưa rất to.</p><hr/>"
                "<p>Sáng ra, nước đã rút.</p><p>Lũ trẻ chạy khắp bãi bồi.</p>"
                '<div class="scene"><hr/></div><p>Chiều về.</p>'
            ),
            ["Sáng ra, nước đã rút.", "Chiều về."],
        )

    def test_a_rule_with_nothing_after_it_marks_nothing(self):
        self.assertEqual(self._after_breaks("<h1>Hết</h1><p>Câu cuối.</p><hr/>"), [])
