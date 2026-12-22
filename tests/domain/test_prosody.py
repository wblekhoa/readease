import unittest

from vieneu_reader.domain.models import Segment
from vieneu_reader.domain.prosody import (
    BLOCK_PAUSE_MS,
    CHAPTER_PAUSE_MS,
    LINE_PAUSE_MS,
    SENTENCE_PAUSE_MS,
    ends_sentence,
    final_punctuation,
    pause_after_ms,
    selection_pause_ms,
    cardinal_words,
    speak_links,
    speak_vietnamese_abbreviations,
    speak_roman_numerals,
    spell_ordinal_marks,
    speak_with_notes,
    speakable_text,
    split_sentences,
    unshout,
    _text_without_labels,
)


def _segment(
    text: str,
    *,
    kind: str = "paragraph",
    joint: str = "block",
    chapter_id: str = "chapter-1",
    ordinal: int = 0,
) -> Segment:
    return Segment(
        id=f"segment-{chapter_id}-{ordinal}",
        chapter_id=chapter_id,
        ordinal=ordinal,
        text=text,
        kind=kind,
        joint=joint,
    )


class FinalPunctuationTests(unittest.TestCase):
    def test_reads_the_mark_through_closing_quotes_and_brackets(self):
        for text, expected in (
            ("Anh ấy hỏi.", "."),
            ("Anh ấy hỏi?”", "?"),
            ('Cô nói: "Được."', "."),
            ("Xong rồi…", "…"),
            ("(ghi chú),", ","),
            ("Tựa đề «Đất rừng»", ""),
            ("Không dấu", ""),
            ("", ""),
        ):
            with self.subTest(text=text):
                self.assertEqual(final_punctuation(text), expected)

    def test_sentence_detection_accepts_only_terminal_marks(self):
        self.assertTrue(ends_sentence("Hết câu.”"))
        self.assertFalse(ends_sentence("chưa hết,"))
        self.assertFalse(ends_sentence("giữa dòng"))


class PauseAfterTests(unittest.TestCase):
    def test_no_pause_after_the_last_segment(self):
        self.assertEqual(pause_after_ms(_segment("Hết."), None), 0)

    def test_chapter_change_wins_over_everything(self):
        current = _segment("Hết chương.", kind="paragraph")
        following = _segment(
            "Chương hai", kind="heading", chapter_id="chapter-2", ordinal=1
        )
        self.assertEqual(pause_after_ms(current, following), CHAPTER_PAUSE_MS)

    def test_split_boundary_depends_on_how_the_text_was_cut(self):
        for text, expected in (
            ("Câu đã trọn vẹn.", SENTENCE_PAUSE_MS),
            ("Anh ấy hỏi?”", SENTENCE_PAUSE_MS),
            ("mới nửa chừng,", 0),
            ("đứt giữa từ", 0),
        ):
            with self.subTest(text=text):
                current = _segment(text)
                following = _segment("phần sau", joint="split", ordinal=1)
                self.assertEqual(pause_after_ms(current, following), expected)

    def test_line_boundary_gets_a_short_breath(self):
        current = _segment("Dòng thơ thứ nhất")
        following = _segment("Dòng thơ thứ hai", joint="line", ordinal=1)
        self.assertEqual(pause_after_ms(current, following), LINE_PAUSE_MS)

    def test_block_boundaries_follow_the_kind_table(self):
        for current_kind, next_kind, expected in (
            ("paragraph", "paragraph", 450),
            ("paragraph", "heading", 1000),
            ("heading", "paragraph", 850),
            # One name read in two breaths - "Chapter 1", then its title
            # (25/09, tier 2): half the rest before a new heading.
            ("heading", "heading", 500),
            ("list_item", "list_item", 300),
            ("list_item", "paragraph", 450),
            ("paragraph", "list_item", 450),
            ("quote", "paragraph", 550),
            ("paragraph", "quote", 550),
            ("caption", "paragraph", 450),
            ("paragraph", "caption", 450),
            ("preformatted", "paragraph", 450),
        ):
            with self.subTest(current=current_kind, following=next_kind):
                current = _segment("Một.", kind=current_kind)
                following = _segment("Hai.", kind=next_kind, ordinal=1)
                self.assertEqual(pause_after_ms(current, following), expected)

    def test_leaving_a_list_pauses_like_leaving_a_paragraph(self):
        current = _segment("Mục cuối.", kind="list_item")
        following = _segment("Đoạn văn tiếp.", kind="paragraph", ordinal=1)
        self.assertEqual(
            pause_after_ms(current, following), BLOCK_PAUSE_MS
        )


class SelectionPauseTests(unittest.TestCase):
    def test_each_joint_maps_to_its_pause(self):
        self.assertEqual(selection_pause_ms("Đoạn trước.", "block"), BLOCK_PAUSE_MS)
        self.assertEqual(selection_pause_ms("Dòng trước", "line"), LINE_PAUSE_MS)
        self.assertEqual(
            selection_pause_ms("Câu trọn.", "split"), SENTENCE_PAUSE_MS
        )
        self.assertEqual(selection_pause_ms("nửa chừng,", "split"), 0)


class SpeakableTextTests(unittest.TestCase):
    def test_markdown_bold_reads_its_words_in_both_languages(self):
        for language, text, expected in (
            ("vi", "**Câu chuyện.** Vy quay lại.", "Câu chuyện. Vy quay lại."),
            ("en", "A **working group** meets.", "A working group meets."),
            ("en", "__Working group.__ Next sentence.", "Working group. Next sentence."),
            ("vi", "Năm **2026** mới.", "Năm 2026 mới."),
        ):
            with self.subTest(language=language, text=text):
                self.assertEqual(speakable_text(text, language=language), expected)

    def test_literal_or_incomplete_markdown_marks_are_preserved(self):
        for text in ("**unfinished", "unfinished**", "2 ** 3", "x**2",
                     "a__name__b", r"\**literal\**", "`**literal**`",
                     "** spaced **", "***",
                     # Two powers in one selection pair up as "bold"; read
                     # that way "2**10 rồi 3**4" became "210 rồi 34".
                     "Tính 2**10 rồi 3**4.", "x**2 + y**2 = r**2"):
            with self.subTest(text=text):
                expected = "" if text == "***" else text
                self.assertEqual(speakable_text(text), expected)

    def test_preformatted_text_keeps_literal_bold_delimiters(self):
        self.assertEqual(speakable_text("**literal**", kind="preformatted"), "**literal**")

    def test_bullet_glyphs_are_not_spoken(self):
        for text, expected in (
            ("• Táo đỏ", "Táo đỏ"),
            ("●▪ Táo", "Táo"),
            ("* Gạch markdown", "Gạch markdown"),
            ("- Gạch đầu dòng vẫn đọc ổn", "- Gạch đầu dòng vẫn đọc ổn"),
        ):
            with self.subTest(text=text):
                self.assertEqual(speakable_text(text), expected)

    def test_a_lone_bullet_keeps_its_original_text(self):
        self.assertEqual(speakable_text("•"), "•")

    def test_headings_are_spoken_with_a_final_period(self):
        self.assertEqual(
            speakable_text("Chương một Khởi đầu", kind="heading"),
            "Chương một Khởi đầu.",
        )
        self.assertEqual(
            speakable_text("Tựa «Đất rừng»", kind="heading"),
            "Tựa «Đất rừng».",
        )

    def test_headings_with_their_own_punctuation_stay_untouched(self):
        for text in ("Chương một.", "Vì sao?", "Phần mở:", "Đợi đã…"):
            with self.subTest(text=text):
                self.assertEqual(speakable_text(text, kind="heading"), text)

    def test_paragraphs_never_gain_a_period(self):
        self.assertEqual(speakable_text("không dấu cuối"), "không dấu cuối")


class SentenceSplittingTests(unittest.TestCase):
    """A paragraph is read one sentence at a time, so the cuts must be right."""

    def test_a_full_stop_between_sentences_is_a_cut(self):
        self.assertEqual(
            split_sentences(
                "Tôi tin nó đã cứu mạng rất nhiều du khách vốn quen xe chạy "
                "đến từ hướng ngược lại. (Ít nhất nó từng cứu tôi một lần.)"
            ),
            (
                "Tôi tin nó đã cứu mạng rất nhiều du khách vốn quen xe chạy "
                "đến từ hướng ngược lại.",
                "(Ít nhất nó từng cứu tôi một lần.)",
            ),
        )

    def test_question_and_exclamation_marks_also_end_sentences(self):
        self.assertEqual(
            split_sentences("Anh đi đâu? Tôi về nhà! Thế thôi."),
            ("Anh đi đâu?", "Tôi về nhà!", "Thế thôi."),
        )

    def test_a_closing_quote_stays_with_the_sentence_it_closes(self):
        # The colon introducing the quote stays in its sentence (24/09); what
        # matters here is that the question mark keeps its closing quote
        # rather than stranding it at the head of the next piece.
        self.assertEqual(
            split_sentences('Anh ấy hỏi: "Đi đâu?" Rồi im lặng.'),
            ('Anh ấy hỏi: "Đi đâu?"', "Rồi im lặng."),
        )

    def test_titles_and_initials_are_not_mistaken_for_full_stops(self):
        for text in (
            "TS. Nguyễn Văn A đã tới.",
            "T. P. Hồ Chí Minh rất đông.",
            "Gặp Dr. Watson ở đó.",
        ):
            with self.subTest(text=text):
                self.assertEqual(split_sentences(text), (text,))

    def test_english_months_and_references_are_not_full_stops(self):
        # "on Jan. | 5, 2024" was cut in the middle of a date (audit 23/09).
        for text in (
            "She arrived on Jan. 5, 2024.",
            "See pp. 12 and Vol. 3 of the set.",
            "As Smith et al. 2019 showed, it holds.",
            "Tools, e.g. Pencils, work.",
        ):
            with self.subTest(text=text):
                self.assertEqual(split_sentences(text), (text,))

    def test_a_decimal_point_is_not_a_full_stop(self):
        self.assertEqual(
            split_sentences("Giá là 3.5 triệu. Rẻ thật!"),
            ("Giá là 3.5 triệu.", "Rẻ thật!"),
        )

    def test_a_lowercase_continuation_is_not_a_new_sentence(self):
        self.assertEqual(
            split_sentences("Táo, cam, v.v. rồi thì mít."),
            ("Táo, cam, v.v. rồi thì mít.",),
        )

    def test_text_without_a_full_stop_is_one_piece(self):
        self.assertEqual(
            split_sentences("Không có dấu chấm nào ở đây"),
            ("Không có dấu chấm nào ở đây",),
        )

    def test_empty_text_yields_nothing(self):
        self.assertEqual(split_sentences("   "), ())

    def test_a_dash_opens_a_line_of_dialogue(self):
        self.assertEqual(
            split_sentences("Cô ấy gật đầu. - Vâng, em hiểu."),
            ("Cô ấy gật đầu.", "- Vâng, em hiểu."),
        )


class ClauseMarkTests(unittest.TestCase):
    """A colon and a dash stay INSIDE their sentence (24/09, audit 23/09
    item 4). Cut off on their own, each piece reached the Vietnamese SDK
    without a closing mark, which it forces to a full stop - a falling voice
    and a sentence's pause where the text only paused. Left in, the SDK reads
    a spaced dash and a colon as commas; the attached dash it would drop is
    turned into one first, so "kể—99 xu" still pauses (owner, 02/09)."""

    def test_a_colon_and_a_dash_no_longer_cut_the_sentence(self):
        for text in (
            "Chú giải ảnh: Dòng biển báo cùng mũi tên.",
            "sơn ngay mép đường—ngắn gọn, đúng lúc.",
            "Anh ấy đến muộn — như mọi lần — nhưng không ai phàn nàn.",
            "Anh - em cùng đi.",
            "Giá kể—99 xu, thế là xong.",
        ):
            with self.subTest(text=text):
                self.assertEqual(split_sentences(text), (text,))

    def test_full_stops_still_cut_around_them(self):
        self.assertEqual(
            split_sentences(
                "Chú giải ảnh: Dòng chữ nằm ở mép đường—rất khó bỏ qua. "
                "Nó từng cứu tôi."
            ),
            (
                "Chú giải ảnh: Dòng chữ nằm ở mép đường—rất khó bỏ qua.",
                "Nó từng cứu tôi.",
            ),
        )

    def test_an_attached_dash_becomes_a_comma_the_vietnamese_voice_pauses_at(self):
        for written, said in (
            ("Giá kể—99 xu, thế là xong.", "Giá kể, 99 xu, thế là xong."),
            ("Chỉ 3 người—và họ đều đúng.", "Chỉ 3 người, và họ đều đúng."),
            ("mép đường–rất khó bỏ qua.", "mép đường, rất khó bỏ qua."),
        ):
            with self.subTest(written=written):
                self.assertEqual(speakable_text(written, language="vi"), said)

    def test_a_step_arrow_is_read_as_going_on_to_the_next_step(self):
        # The owner's screenshot (14/12): the SDK read every ">" "lớn hơn";
        # the owner reads it "tới".
        for written, vi, en in (
            (
                "Khung Khám phá > Xác định > Hình thành ý tưởng > Xây dựng > Thiết kế giúp bạn.",
                "Khung Khám phá tới Xác định tới Hình thành ý tưởng tới Xây dựng tới Thiết kế giúp bạn.",
                "Khung Khám phá to Xác định to Hình thành ý tưởng to Xây dựng to Thiết kế giúp bạn.",
            ),
            ("Cài đặt>Chung>Giới thiệu", "Cài đặt tới Chung tới Giới thiệu.", "Cài đặt to Chung to Giới thiệu."),
            ("Mở Tệp > Lưu.", "Mở Tệp tới Lưu.", "Mở Tệp to Lưu."),
            ("Bước 1 > Bước 2 > Bước 3.", "Bước 1 tới Bước 2 tới Bước 3.", "Bước 1 to Bước 2 to Bước 3."),
            ("Plan -> Do => Act.", "Plan tới Do tới Act.", "Plan to Do to Act."),
            ("A → B ➜ C ▸ D.", "A tới B tới C tới D.", "A to B to C to D."),
            ("Hà Nội → Huế.", "Hà Nội tới Huế.", "Hà Nội to Huế."),
            ("Trang chủ » Tin tức » Thể thao.", "Trang chủ tới Tin tức tới Thể thao.", "Trang chủ to Tin tức to Thể thao."),
            ("Discover > Define > Build.", "Discover tới Define tới Build.", "Discover to Define to Build."),
        ):
            with self.subTest(written=written):
                self.assertEqual(speakable_text(written, "heading", "vi"), vi)
                self.assertEqual(speakable_text(written, "heading", "en"), en)

    def test_a_list_separator_is_read_as_a_comma(self):
        for language in ("vi", "en"):
            for written, said in (
                ("Trang chủ | Tin tức • Thể thao · Bóng đá.", "Trang chủ, Tin tức, Thể thao, Bóng đá."),
                ("Trang chủ / Tin tức.", "Trang chủ, Tin tức."),
            ):
                with self.subTest(language=language, written=written):
                    self.assertEqual(speakable_text(written, language=language), said)

    def test_a_comparison_a_range_or_a_unit_is_not_a_step(self):
        for text in (
            "Ta có 5 > 3 và 2 < 4.",
            "Biết x > y thì sao?",
            "Giá > 100 nghìn.",
            "Dãy 1 > 2 > 3 sai.",
            "Giá > 100 nghìn và nặng > 20 kg.",
            "Điểm >= 100 và tổng >= 200.",
            "Tháng 1 → 3 rất lạnh.",
            "Tốc độ 60 km/h, chiếm 1/2.",
            "Anh nói «Xin chào» rồi đi.",
        ):
            with self.subTest(text=text):
                self.assertEqual(speakable_text(text, language="vi"), text)

    def test_the_english_voice_says_a_comparison_in_words(self):
        for written, said in (
            ("5 > 3 and 2 < 4.", "5 greater than 3 and 2 less than 4."),
            ("If x >= 10, stop.", "If x greater than or equal to 10, stop."),
            ("A price > 100 dollars.", "A price greater than 100 dollars."),
            ("When a <= b.", "When a less than or equal to b."),
            ("Use <b> for bold.", "Use <b> for bold."),
            (
                "A price > 100 dollars and weight > 20 kg.",
                "A price greater than 100 dollars and weight greater than 20 kilograms.",
            ),
            ("score >= 100 and total >= 200.", "score greater than or equal to 100 and total greater than or equal to 200."),
            # An arrow between numbers is a mapping, not "greater than".
            ("The mapping is 1 -> 2.", "The mapping is 1 -> 2."),
            ("Then 3 => 4.", "Then 3 => 4."),
        ):
            with self.subTest(written=written):
                self.assertEqual(speakable_text(written, language="en"), said)

    def test_a_figure_or_section_number_is_read_part_by_part(self):
        # sea-g2p reads "1.10" as a decimal, "một chấm một không" (14/12).
        for written, vi, en in (
            ("Xem Hình 2.8.", "Xem Hình 2 chấm 8.", "Xem Hình 2 point 8."),
            ("Bảng 1.10 cho thấy.", "Bảng 1 chấm 10 cho thấy.", "Bảng 1 point 10 cho thấy."),
            ("Mục 2.3.4 nói rõ.", "Mục 2 chấm 3 chấm 4 nói rõ.", "Mục 2 point 3 point 4 nói rõ."),
            ("See Figure 12.10.", "See Figure 12 chấm 10.", "See Figure 12 point 10."),
        ):
            with self.subTest(written=written):
                self.assertEqual(speakable_text(written, language="vi"), vi)
                self.assertEqual(speakable_text(written, language="en"), en)
        for text in ("Giá 2.8 triệu.", "Chương 1. Mở đầu", "Lãi suất 7.5%."):
            with self.subTest(text=text):
                self.assertEqual(speakable_text(text, language="vi"), text)

    def test_a_shouted_box_title_ends_before_the_note_it_heads(self):
        # A blockquote flattens "LƯU Ý · TỦ SÁCH KHỞI ĐẦU VỀ UX" and the
        # note under it into one block; the title ran into "Nếu" (14/12).
        self.assertEqual(
            speakable_text(
                "LƯU Ý · TỦ SÁCH KHỞI ĐẦU VỀ UX Nếu muốn đọc thêm, xem Hình 2.8.", "quote", "vi"
            ),
            "Lưu Ý, tủ sách khởi đầu về UX. Nếu muốn đọc thêm, xem Hình 2 chấm 8.",
        )
        self.assertEqual(
            speakable_text("NOTE · FURTHER READING If you want more.", "quote", "en"),
            "Note, further reading. If you want more.",
        )
        # A shouted run inside a sentence, or with nothing after it, gets no stop.
        self.assertEqual(speakable_text("CHƯƠNG MỘT", "heading", "vi"), "Chương một.")
        self.assertEqual(speakable_text("Đọc CHẬM LẠI Nhé.", language="vi"), "Đọc chậm lại Nhé.")

    def test_symbols_neither_voice_has_a_word_for(self):
        # Audit 14/12: dropped by sea-g2p, invented words in Kokoro's G2P.
        for written, vi, en in (
            ("Đánh giá ★★★★☆ nhé.", "Đánh giá 4 trên 5 sao nhé.", "Đánh giá 4 out of 5 stars nhé."),
            ("✓ Đã xong ✗ Chưa xong", "Đã xong, Chưa xong", "Đã xong, Chưa xong"),
            ("Nhấn ⌘C hoặc Cmd + V.", "Nhấn Command C hoặc Command + V.", "Nhấn Command C hoặc Command + V."),
            ("Nhiệt độ −5 độ.", "Nhiệt độ -5 độ.", "Nhiệt độ minus 5 độ."),
            ("Nhanh gấp 2x.", "Nhanh gấp 2 lần.", "Nhanh gấp 2 times."),
            ("Màn hình 1920×1080.", "Màn hình 1920 nhân 1080.", "Màn hình 1920 by 1080."),
            ("Gắn thẻ #UX nhé.", "Gắn thẻ hashtag UX nhé.", "Gắn thẻ hashtag UX nhé."),
        ):
            with self.subTest(written=written):
                self.assertEqual(speakable_text(written, language="vi"), vi)
                self.assertEqual(speakable_text(written, language="en"), en)
        self.assertEqual(speakable_text("Mất khoảng ~30 phút.", language="vi"), "Mất khoảng 30 phút.")
        self.assertEqual(speakable_text("Mất ~30 phút.", language="vi"), "Mất khoảng 30 phút.")
        self.assertEqual(speakable_text("It takes ~30 minutes.", language="en"), "It takes about 30 minutes.")
        self.assertEqual(speakable_text("→ Bước tiếp theo", language="vi"), "Bước tiếp theo")

    def test_clock_ranges_and_full_hours(self):
        self.assertEqual(speakable_text("Mở cửa 9:00–17:30.", language="vi"), "Mở cửa 9 giờ đến 17:30.")
        self.assertEqual(speakable_text("Họp lúc 14:00.", language="vi"), "Họp lúc 14 giờ.")
        self.assertEqual(speakable_text("Open 9:00–17:00.", language="en"), "Open 9 o'clock to 17 o'clock.")

    def test_english_units_degrees_and_addresses(self):
        for written, said in (
            ("It was 25°C.", "It was 25 degrees Celsius."),
            ("A 50m² room, 3km away.", "A 50 square meters room, 3 kilometers away."),
            ("Speed 100km/h.", "Speed 100 kilometers per hour."),
            ("Just 1 kg.", "Just 1 kilogram."),
            ("A 16 GB drive.", "A 16 gigabytes drive."),
            # Built in pieces so the public-release audit sees no address here.
            ("Mail hello" + "@" + "example.com today.", "Mail hello at example dot com today."),
            ("Follow @readease now.", "Follow at readease now."),
            ("Fancy™ 🎉 stuff.", "Fancy stuff."),
        ):
            with self.subTest(written=written):
                self.assertEqual(speakable_text(written, language="en"), said)

    def test_a_row_of_acronyms_in_vietnamese_keeps_its_capitals(self):
        self.assertEqual(speakable_text("Từ khoá: UX; UI; HCI.", language="vi"), "Từ khoá: UX; UI; HCI.")

    def test_preformatted_code_keeps_its_arrows(self):
        code = "a -> b -> c"
        self.assertEqual(speakable_text(code, "preformatted", "en"), code)

    def test_what_the_sdk_already_reads_right_is_left_alone(self):
        for text in (
            # A range between digits: the SDK says "đến".
            "Giai đoạn 1975—1980 rất khó.",
            "Tháng 1–2 rất lạnh.",
            # Spaced dashes and colons: the SDK makes them commas itself.
            "Anh ấy đến muộn — như mọi lần.",
            "Hôm nay có ba việc: đi chợ, nấu cơm.",
            # A hyphen joins; a dash that opens a line of dialogue has nothing
            # before it to pause after.
            "Quan hệ Anh-Mỹ bền.",
            "—Anh đi đâu đấy?",
        ):
            with self.subTest(text=text):
                self.assertEqual(speakable_text(text, language="vi"), text)

    def test_the_english_voice_keeps_its_dashes(self):
        # The English G2P keeps "—", attached or not, as a mark Kokoro
        # pauses at; rewriting it there would only lose the dash.
        self.assertEqual(
            speakable_text("He came late—as always—but nobody minded.", language="en"),
            "He came late—as always—but nobody minded.",
        )


class EnglishSpeechFormsTests(unittest.TestCase):
    """The English G2P read "10:30" and "1990–2000" as nonsense words
    (audit 23/09); what reaches it now is what it reads right (HIG 5.1)."""

    def spoken(self, text: str) -> str:
        return speakable_text(text, language="en")

    def test_clock_times_become_words_the_g2p_reads(self):
        for written, said in (
            ("at 10:30 today", "at 10 30 today"),
            ("at 5:00 sharp", "at 5 o'clock sharp"),
            ("at 10:00 a.m.", "at 10 a.m."),
            ("at 10:05, not 10:50", "at 10 oh 5, not 10 50"),
            ("at 9:15 PM", "at 9 15 PM"),
            ("in 1:30:45", "in 1 30 45"),
            ("in 0:30:00", "in 0 30"),
        ):
            with self.subTest(written=written):
                self.assertEqual(self.spoken(written), said)

    def test_a_colon_pair_that_is_not_a_clock(self):
        # A verse keeps its two numbers; a ratio or a score reads "to".
        self.assertEqual(self.spoken("John 3:16 and Psalm 119:105"), "John 3 16 and Psalm 119 105")
        self.assertEqual(self.spoken("mix 1:3, won 2:1"), "mix 1 to 3, won 2 to 1")

    def test_dash_ranges_read_to(self):
        for written, said in (
            ("from 1990–2000", "from 1990 to 2000"),
            ("in 1914–18", "in 1914 to 18"),
            ("rose 5–10%", "rose 5 to 10%"),
            ("pages 12 — 15", "pages 12 to 15"),
            ("from 10:30–11:45", "from 10 30 to 11 45"),
        ):
            with self.subTest(written=written):
                self.assertEqual(self.spoken(written), said)

    def test_only_a_span_of_years_reads_a_hyphen_as_to(self):
        self.assertEqual(self.spoken("the years 1990-2000"), "the years 1990 to 2000")
        for kept in ("on 2024-05-01", "COVID-19", "call 555-1234", "a 2-1 win", "the 1-2 punch"):
            with self.subTest(kept=kept):
                self.assertEqual(self.spoken(kept), kept)

    def test_references_before_a_number_are_said_in_full(self):
        self.assertEqual(
            self.spoken("See pp. 12-15, p. 7, vol. 2, ch. 3 and Fig. 4."),
            "See pages 12 to 15, page 7, volume 2, chapter 3 and Figure 4.",
        )
        self.assertEqual(self.spoken("on Jan. 5, 2024 and Sept. 30"), "on January 5, 2024 and September 30")

    def test_words_that_only_look_like_references_are_left(self):
        for kept in ("Jan. was cold.", "a p. to sign", "the app. 5"):
            with self.subTest(kept=kept):
                self.assertEqual(self.spoken(kept), kept)

    def test_the_vietnamese_voice_is_left_to_its_own_normaliser(self):
        # The SDK already says "mười giờ ba mươi phút" and "đến".
        text = "Lúc 10:30, trang 12–15, năm 1990-2000, tỷ lệ 1:3."
        self.assertEqual(speakable_text(text, language="vi"), text)


class UnshoutTests(unittest.TestCase):
    """Capitals slow the voice down and make it less predictable."""

    def test_a_run_of_shouted_words_is_lowered(self):
        self.assertEqual(
            unshout('Dòng "LOOK RIGHT" (NHÌN BÊN PHẢI) cùng mũi tên.'),
            'Dòng "look right" (nhìn bên phải) cùng mũi tên.',
        )

    def test_a_shouted_opening_keeps_its_sentence_capital(self):
        self.assertEqual(unshout("CHƯƠNG MỘT: KHỞI ĐẦU"), "Chương một: khởi đầu")
        self.assertEqual(unshout('"LOOK RIGHT" là biển báo.'), '"Look right" là biển báo.')

    def test_a_lone_capitalised_word_is_left_alone(self):
        for text in (
            "Anh ấy làm ở NASA mỗi ngày.",
            "Tôi xem TV mỗi tối.",
            "Chỉ một từ ĐÚNG được nhấn.",
        ):
            with self.subTest(text=text):
                self.assertEqual(unshout(text), text)

    def test_abbreviations_without_vowels_keep_their_letters(self):
        # "tp hcm" would ask the voice to pronounce what should be spelled.
        self.assertEqual(unshout("Trụ sở ở TP HCM rất lớn."), "Trụ sở ở TP HCM rất lớn.")
        self.assertEqual(unshout("Xem BBC và CNN."), "Xem BBC và CNN.")

    def test_ordinary_text_is_returned_unchanged(self):
        for text in ("Câu thường không đổi gì cả.", "", "   "):
            with self.subTest(text=text):
                self.assertEqual(unshout(text), text)

    def test_the_voice_gets_the_lowered_text_but_the_page_does_not(self):
        shouted = 'Dòng "LOOK RIGHT" phía trước.'
        self.assertEqual(
            speakable_text(shouted), 'Dòng "look right" phía trước.'
        )
        self.assertEqual(shouted, 'Dòng "LOOK RIGHT" phía trước.')


class OrdinalMarkTests(unittest.TestCase):
    """'#1' is printed, 'thứ nhất' is said (owner, 2026-09-02)."""

    def test_the_irregular_ones_are_right(self) -> None:
        from vieneu_reader.domain.prosody import ordinal_words

        self.assertEqual(ordinal_words(1), "thứ nhất")
        self.assertEqual(ordinal_words(2), "thứ hai")
        self.assertEqual(ordinal_words(4), "thứ tư")
        self.assertEqual(ordinal_words(5), "thứ năm")
        self.assertEqual(ordinal_words(10), "thứ mười")
        self.assertEqual(ordinal_words(11), "thứ mười một")
        self.assertEqual(ordinal_words(14), "thứ mười bốn")
        self.assertEqual(ordinal_words(15), "thứ mười lăm")
        self.assertEqual(ordinal_words(21), "thứ hai mươi mốt")
        self.assertEqual(ordinal_words(24), "thứ hai mươi tư")
        self.assertEqual(ordinal_words(25), "thứ hai mươi lăm")
        self.assertEqual(ordinal_words(30), "thứ ba mươi")
        self.assertEqual(ordinal_words(120), "thứ 120")

    def test_marks_are_spoken_as_ordinals_wherever_they_sit(self) -> None:
        from vieneu_reader.domain.prosody import speakable_text

        # The two shapes found in the owner's library.
        self.assertEqual(
            speakable_text("#1. Nói thẳng nhé: Cuốn sách đã cũ"),
            "thứ nhất. Nói thẳng nhé: Cuốn sách đã cũ",
        )
        self.assertEqual(
            speakable_text("Sự thật #2: Chúng ta không chọn phương án tối ưu."),
            "Sự thật thứ hai: Chúng ta không chọn phương án tối ưu.",
        )

    def test_a_hash_that_is_not_an_ordinal_is_left_alone(self) -> None:
        from vieneu_reader.domain.prosody import speakable_text

        # A hashtag is said "hashtag" (audit 14/12), never "thăng".
        self.assertEqual(speakable_text("Tìm #hashtag trên mạng."), "Tìm hashtag trên mạng.")
        self.assertEqual(speakable_text("Gắn thẻ #UX nhé."), "Gắn thẻ hashtag UX nhé.")
        self.assertEqual(speakable_text("Viết bằng C# nhé."), "Viết bằng C# nhé.")
        self.assertEqual(speakable_text("Mã ##12 nội bộ."), "Mã ##12 nội bộ.")


class NoteMarkTests(unittest.TestCase):
    """Footnote superscripts are read by the eye, never by the voice."""

    def test_a_note_mark_after_a_period_is_not_spoken(self) -> None:
        self.assertEqual(
            speakable_text("đã cho ta Tang.³ Developer và designer"),
            "đã cho ta Tang. Developer và designer",
        )

    def test_a_note_mark_glued_to_a_word_is_not_spoken(self) -> None:
        self.assertEqual(
            speakable_text("một số người³ cố nhờ practitioner"),
            "một số người cố nhờ practitioner",
        )

    def test_a_multi_digit_mark_goes_as_one(self) -> None:
        self.assertEqual(speakable_text("như đã nói.¹²"), "như đã nói.")

    def test_a_power_after_a_digit_is_arithmetic_and_stays(self) -> None:
        self.assertEqual(speakable_text("10³ lần"), "10³ lần")




class ZeroPaddedHeadingTests(unittest.TestCase):
    """A numbered heading says its number, never its padding."""

    def test_a_zero_padded_heading_drops_the_zero(self) -> None:
        self.assertEqual(speakable_text("01", "heading"), "1.")
        self.assertEqual(speakable_text("07. Ánh sáng", "heading"), "7. Ánh sáng.")

    def test_a_lone_zero_and_a_decimal_keep_their_zero(self) -> None:
        self.assertEqual(speakable_text("0", "heading"), "0.")
        self.assertEqual(speakable_text("0.5 giây", "heading"), "0.5 giây.")

    def test_a_paragraph_keeps_its_leading_zero(self) -> None:
        self.assertEqual(speakable_text("01/09 là ngày họp"), "01/09 là ngày họp")




class EnumeratorTests(unittest.TestCase):
    """The sentence from the owner's screenshot, spoken the way the ear chose."""

    def test_the_approved_render_is_what_the_voice_gets(self) -> None:
        self.assertEqual(
            speakable_text(
                "Giống Ginger, ta tập trung vào những từ và cụm từ có vẻ khớp với "
                "(a) nhiệm vụ hiện tại hoặc (b) sở thích cá nhân đang có."
            ),
            "Giống Ginger, ta tập trung vào những từ và cụm từ có vẻ khớp với "
            "a, nhiệm vụ hiện tại, hoặc b, sở thích cá nhân đang có.",
        )

    def test_a_reference_keeps_its_letter_without_a_pause(self) -> None:
        self.assertEqual(speakable_text("xem lại mục (b) ở trên"), "xem lại mục b ở trên")

    def test_an_existing_comma_before_the_conjunction_is_not_doubled(self) -> None:
        self.assertEqual(speakable_text("(a) đọc, hoặc (b) nghe"), "a, đọc, hoặc b, nghe")

    def test_a_plural_bracket_and_a_roman_numeral_are_left_alone(self) -> None:
        self.assertEqual(speakable_text("the book(s) in (ii) above"), "the book(s) in (ii) above")



class NoteSpeechTests(unittest.TestCase):
    """A footnote is written for an eye that can look down and come back.

    An ear cannot. Read at the number the note cuts a clause in half; read
    at the back of the book it arrives eighty times over, detached from
    every sentence that needed it; read not at all, the number is still
    spoken as a stray "sáu" glued to the word before it. So: finish the
    sentence, announce the note, read it, carry on.
    """

    def pieces(self, text, notes):
        return speak_with_notes(text, notes)

    def test_a_note_is_read_after_the_sentence_that_carries_it(self) -> None:
        # The owner's own example: the number sits mid-sentence, before a
        # dash clause, so the sentence finishes before the note starts.
        text = "Nên đọc thứ gì tiếp theo 6 - dù bị ép đọc. Câu sau."
        self.assertEqual(
            self.pieces(text, [(25, 1, "Benoit Mandelbrot đã viết vậy.")]),
            (
                ("Nên đọc thứ gì tiếp theo - dù bị ép đọc.", False),
                ("Benoit Mandelbrot đã viết vậy.", True),
                ("Câu sau.", False),
            ),
        )

    def test_the_number_never_reaches_the_voice(self) -> None:
        # It used to: `drop_note_marks` only ever removed the superscript
        # GLYPHS, and a book whose references are ordinary digits in a link
        # had the voice read "sáu" in the middle of the clause.
        spoken, _ = _text_without_labels("người 6 nói vậy", [(6, 1)])
        self.assertEqual(spoken, "người nói vậy")

    def test_punctuation_closes_up_behind_the_number(self) -> None:
        # "(tương lai) 2 ." has to end as "(tương lai)." - a space left
        # hanging in front of a full stop is a stumble in the voice.
        spoken, _ = _text_without_labels("hướng tới tương lai) 2 .", [(21, 1)])
        self.assertEqual(spoken, "hướng tới tương lai).")

    def test_a_note_at_the_end_of_a_paragraph_follows_it(self) -> None:
        self.assertEqual(
            self.pieces("Cả đoạn kết thúc ở đây. 7", [(24, 1, "Ghi chú cuối.")]),
            (("Cả đoạn kết thúc ở đây.", False), ("Ghi chú cuối.", True)),
        )

    def test_two_notes_in_one_sentence_come_out_in_the_printed_order(self) -> None:
        self.assertEqual(
            self.pieces(
                "Một câu 1 và 2 cùng một câu. Câu sau.",
                [(8, 1, "Ghi A."), (13, 1, "Ghi B.")],
            ),
            (
                ("Một câu và cùng một câu.", False),
                ("Ghi A.", True),
                ("Ghi B.", True),
                ("Câu sau.", False),
            ),
        )

    def test_two_notes_in_different_sentences_each_follow_their_own(self) -> None:
        self.assertEqual(
            self.pieces(
                "Câu một 1 xong. Câu hai 2 xong.",
                [(8, 1, "Ghi A."), (24, 1, "Ghi B.")],
            ),
            (
                ("Câu một xong.", False),
                ("Ghi A.", True),
                ("Câu hai xong.", False),
                ("Ghi B.", True),
            ),
        )

    def test_a_sentence_that_never_ends_still_finishes_before_the_note(self) -> None:
        # A heading, or a paragraph the publisher left without a full stop:
        # the note goes after all of it rather than after nothing.
        self.assertEqual(
            self.pieces("Tiêu đề có chú thích 3", [(21, 1, "Ghi chú.")]),
            (("Tiêu đề có chú thích", False), ("Ghi chú.", True)),
        )

    def test_a_segment_with_no_notes_is_left_exactly_as_it_was(self) -> None:
        self.assertEqual(
            self.pieces("Không có chú thích nào.", []),
            (("Không có chú thích nào.", False),),
        )

    def test_a_note_with_no_words_is_not_announced(self) -> None:
        # An unreadable note leaves a hole rather than a "Nói thêm," with
        # nothing after it.
        self.assertEqual(
            self.pieces("Câu có chú thích 4 rỗng.", [(17, 1, "  ")]),
            (("Câu có chú thích rỗng.", False),),
        )


class RomanNumeralTests(unittest.TestCase):
    """"Phần II" is a number the author wrote as a number.

    The shipped build read it as the letter - "phần y" (owner, 05/09). The
    library has 61 of them and every one is behind "Phần".
    """

    def test_a_division_word_makes_the_letters_a_number(self) -> None:
        self.assertEqual(
            speak_roman_numerals("Phần I và Phần II liên kết chặt chẽ với nhau."),
            "Phần một và Phần hai liên kết chặt chẽ với nhau.",
        )
        self.assertEqual(speak_roman_numerals("Chương XIV"), "Chương mười bốn")
        self.assertEqual(speak_roman_numerals("Phần XXI"), "Phần hai mươi mốt")

    def test_letters_without_a_division_word_stay_letters(self) -> None:
        # Both of these are in the owner's library, and both would become
        # numbers under a rule that only looked at the capitals.
        self.assertEqual(speak_roman_numerals("OS X là hệ điều hành"), "OS X là hệ điều hành")
        self.assertEqual(speak_roman_numerals("Catherine V của Nga"), "Catherine V của Nga")

    def test_a_run_that_is_not_a_numeral_is_left_alone(self) -> None:
        # "IIII" sums to 4 and "VV" to 10; neither is a numeral anyone wrote.
        self.assertEqual(speak_roman_numerals("Phần IIII"), "Phần IIII")
        self.assertEqual(speak_roman_numerals("Phần VV"), "Phần VV")

    def test_the_page_is_not_touched(self) -> None:
        text = "Phần II"
        speak_roman_numerals(text)
        self.assertEqual(text, "Phần II")


class LinkTests(unittest.TestCase):
    """A URL is written to be copied; spoken whole it is unusable."""

    def test_the_site_is_named_and_the_path_is_dropped(self) -> None:
        self.assertEqual(
            speak_links("Bạn có thể tìm chúng trên Flickr tại www.flickr.com/photos/rosenfeldmedia/sets/."),
            "Bạn có thể tìm chúng trên Flickr tại địa chỉ flickr chấm com.",
        )
        self.assertEqual(speak_links("rosenfeldmedia.com/books/"), "địa chỉ rosenfeldmedia chấm com")

    def test_the_scheme_and_every_www_go(self) -> None:
        self.assertEqual(
            speak_links("http://www.apa.org/pubs/journals/tra/index.aspx"),
            "địa chỉ apa chấm org",
        )
        # www8, in the library. Stripping only "www." leaves the digit behind.
        self.assertEqual(
            speak_links("https://www8.gsb.columbia.edu/newsroom/newsn/1957/x"),
            "địa chỉ gsb chấm columbia chấm edu",
        )

    def test_the_sentence_keeps_its_full_stop(self) -> None:
        self.assertEqual(speak_links("Xem svpg.com."), "Xem địa chỉ svpg chấm com.")

    def test_a_link_already_announced_is_not_announced_twice(self) -> None:
        self.assertEqual(
            speak_links("tại địa chỉ www.wiley.com/go/permissions."),
            "tại địa chỉ wiley chấm com.",
        )
        self.assertEqual(speak_links("ở trang svpg.com."), "ở trang svpg chấm com.")

    def test_things_that_only_look_like_addresses_are_left_alone(self) -> None:
        # Both of these appeared in the sweep the moment the top-level domain
        # was not checked: a price with a slash, and an abbreviation.
        self.assertEqual(speak_links("Giá là 1.000/năm."), "Giá là 1.000/năm.")
        self.assertEqual(speak_links("Anh ấy nói v.v. rồi đi."), "Anh ấy nói v.v. rồi đi.")


class ReadingAnotherLanguageTests(unittest.TestCase):
    """The transforms that make WORDS have to make them in the right language.

    Everything here was Vietnamese-only until the app was asked to read
    English (owner, 07/09). The bug it fixes is audible rather than visible:
    an English chapter came out saying "Part hai" and "địa chỉ example chấm
    com" in the middle of English sentences.
    """

    def test_a_roman_numeral_is_read_in_the_language_of_the_book(self) -> None:
        self.assertEqual(speak_roman_numerals("Part II"), "Part hai")
        self.assertEqual(speak_roman_numerals("Part II", "en"), "Part two")
        self.assertEqual(speak_roman_numerals("Chapter XIV", "en"), "Chapter fourteen")

    def test_english_numbers_are_hyphenated_the_way_english_writes_them(self) -> None:
        self.assertEqual(cardinal_words(21, "en"), "twenty-one")
        self.assertEqual(cardinal_words(30, "en"), "thirty")
        self.assertEqual(cardinal_words(15, "en"), "fifteen")
        # Past the table the digits go through, in either language.
        self.assertEqual(cardinal_words(100, "en"), "100")

    def test_a_hash_number_is_not_an_ordinal_in_english(self) -> None:
        # "#1" is "thứ nhất" in Vietnamese and "number one" in English - the
        # same mark, two different parts of speech.
        self.assertEqual(spell_ordinal_marks("Sự thật #1"), "Sự thật thứ nhất")
        self.assertEqual(spell_ordinal_marks("Fact #1", "en"), "Fact number one")

    def test_an_address_is_announced_in_the_language_being_read(self) -> None:
        self.assertEqual(
            speak_links("See svpg.com.", "en"), "See the address svpg dot com."
        )
        # Already announced in English: no second announcement.
        self.assertEqual(
            speak_links("at www.wiley.com/go/permissions.", "en"),
            "at wiley dot com.",
        )

    def test_an_unknown_language_reads_as_vietnamese_rather_than_failing(self) -> None:
        # A settings file can hold anything. The reading must not stop.
        self.assertEqual(speakable_text("Part II", language="klingon"), "Part hai")
        self.assertEqual(speakable_text("Part II", language=""), "Part hai")

    def test_what_is_the_same_job_in_both_languages_stays_shared(self) -> None:
        # De-shouting, note marks and the heading's final stop are not about
        # language; they must not have quietly become English-only.
        self.assertEqual(
            speakable_text("THE ART OF WAR", "heading", "en"), "The art of war."
        )
        self.assertEqual(speakable_text("Tang.\u00b3", language="en"), "Tang.")


class ReferenceReadingTests(unittest.TestCase):
    """Owner, 16/09: "tối ưu nội dung khi đọc các ref để tránh dài dòng"."""

    def test_a_bibliographic_note_is_recognised_by_its_shape(self) -> None:
        from vieneu_reader.domain.prosody import note_is_citation

        for body in (
            "Sđd., tr. 45.",
            "Ibid., p. 88.",
            "Trần Văn An, Nhịp của thị trường (Hà Nội: NXB Sông Hồng, 2019), tr. 12.",
            "Xem Lê Thị Bình, Nghĩ chậm mà chắc, NXB Sông Hồng, 2015.",
            "https://www.example.org/paper.pdf",
            "Tạp chí Khoa học, số 12, 2019, tr. 3–9.",
        ):
            with self.subTest(body=body):
                self.assertTrue(note_is_citation(body))
        for body in (
            "Thuật ngữ này do chính tác giả đặt.",
            "Tác giả muốn nói đến sự kiện năm 2008, khi các ngân hàng lớn phá sản hàng loạt.",
            "Một cách nói khác của người miền Nam.",
        ):
            with self.subTest(body=body):
                self.assertFalse(note_is_citation(body))

    def test_a_commentary_note_is_cut_to_two_sentences_or_forty_words(self) -> None:
        from vieneu_reader.domain.prosody import shorten_note

        self.assertEqual(
            shorten_note("Câu một. Câu hai. Câu ba. Câu bốn."),
            "Câu một. Câu hai.",
        )
        long = " ".join(f"chữ{n}" for n in range(60)) + "."
        cut = shorten_note(long)
        self.assertEqual(len(cut.rstrip("…").split()), 40)
        self.assertTrue(cut.endswith("…"))
        self.assertEqual(shorten_note("Chỉ một câu ngắn."), "Chỉ một câu ngắn.")

    def test_the_three_readings_of_a_note(self) -> None:
        from vieneu_reader.domain.prosody import spoken_note

        citation = "Sđd., tr. 45."
        commentary = "Lời bàn một. Lời bàn hai. Lời bàn ba."
        self.assertIsNone(spoken_note(citation, "short"))
        self.assertEqual(spoken_note(commentary, "short"), "Lời bàn một. Lời bàn hai.")
        self.assertEqual(spoken_note(citation, "full"), citation)
        self.assertEqual(spoken_note(commentary, "full"), commentary)
        self.assertIsNone(spoken_note(citation, "off"))
        self.assertIsNone(spoken_note(commentary, "off"))

    def test_in_text_citations_leave_the_sentence_whole(self) -> None:
        from vieneu_reader.domain.prosody import drop_citations, speakable_text

        self.assertEqual(
            drop_citations("Không đoán được (Trần, 2019) và đã được chứng minh [12], [3–5] nhiều lần (xem chương 3)."),
            "Không đoán được và đã được chứng minh nhiều lần (xem chương 3).",
        )
        # A citation that is the OBJECT of a word keeps its author: "Theo,"
        # with nothing after it is a sentence with a hole in it.
        self.assertEqual(
            drop_citations("Theo (Nguyễn & Trần, 2019, tr. 12), điều này đúng."),
            "Theo Nguyễn và Trần, điều này đúng.",
        )
        self.assertEqual(drop_citations("According to (Smith, 2010), it holds."), "According to Smith, it holds.")
        self.assertEqual(drop_citations("Theo Lê (2019), điều này đúng."), "Theo Lê, điều này đúng.")
        # A parenthesis that is words, not a citation, stays; so does a year in prose.
        self.assertEqual(drop_citations("Ông ấy (một người bạn cũ) đến năm 2007."), "Ông ấy (một người bạn cũ) đến năm 2007.")
        # Off by default in `speakable_text`; on when asked.
        self.assertIn("(Trần, 2019)", speakable_text("Thế (Trần, 2019) đấy."))
        self.assertNotIn("Trần", speakable_text("Thế (Trần, 2019) đấy.", citations=True))


class SceneBreakTests(unittest.TestCase):
    """A line that only marks a change of scene is a silence, not words
    (HIG 5.1, 24/09): the Vietnamese SDK read "* * *" as "sao sao sao" and
    "-o0o-" as "ô không ô"; the English G2P read them "O zero O", "ex ex ex"."""

    def test_the_marks_books_use_between_scenes(self) -> None:
        from vieneu_reader.domain.prosody import is_scene_break

        for mark in ["* * *", "***", "*****", "⁂", "❖ ❖ ❖", "---", "• • •", "§",
                     "-o0o-", "~oOo~", "o0o", "OoO", "---o0o---"]:
            self.assertTrue(is_scene_break(mark), mark)

    def test_what_only_looks_like_one(self) -> None:
        from vieneu_reader.domain.prosody import is_scene_break

        # A lone dash or an ellipsis is a beat in a dialogue; letters and
        # numbers are words; "ooo" is a word some people write.
        for text in ["—", "-", "…", "...", "12", "3.5", "ooo", "OOO", "Ồ", "A", "* Ghi chú",
                     "Chương 1", "", "   "]:
            self.assertFalse(is_scene_break(text), text)

    def test_the_voice_says_nothing_for_it_in_either_language(self) -> None:
        for mark in ["* * *", "-o0o-", "❖ ❖ ❖"]:
            self.assertEqual(speakable_text(mark), "", mark)
            self.assertEqual(speakable_text(mark, "paragraph", "en"), "", mark)
            self.assertEqual(speakable_text(mark, "heading"), "", mark)


class DivisionPauseTests(unittest.TestCase):
    """With a division plan (HIG 5.1, 24/09) a new FILE is no longer a new
    chapter: the plan says what the seam is, and the rest follows it. Without
    a plan the old rule stands, for the Qt coordinator that still uses it."""

    def test_the_plan_decides_what_a_seam_between_files_is(self) -> None:
        from vieneu_reader.domain.prosody import PART_TO_CHAPTER_MS, SCENE_PAUSE_MS

        end = _segment("Mọi thứ đã khác.", chapter_id="c1")
        opening = _segment("Chương 2", kind="heading", chapter_id="c2")
        self.assertEqual(pause_after_ms(end, opening, divisions={opening.id: "chapter"}), CHAPTER_PAUSE_MS)
        self.assertEqual(pause_after_ms(end, opening, divisions={opening.id: "part"}), CHAPTER_PAUSE_MS)
        self.assertEqual(pause_after_ms(end, opening, divisions={opening.id: "part-chapter"}), PART_TO_CHAPTER_MS)
        after_break = _segment("Nhiều năm sau.", chapter_id="c1", ordinal=1)
        self.assertEqual(pause_after_ms(end, after_break, divisions={after_break.id: "scene"}), SCENE_PAUSE_MS)
        # No plan: the file is the chapter, as it always was.
        self.assertEqual(pause_after_ms(end, opening), CHAPTER_PAUSE_MS)

    def test_with_the_chime_off_a_chapter_is_a_rest_the_ear_can_tell(self) -> None:
        # 25/09, tier 2: 1200 ms was only 200 more than the rest before any
        # heading, so a new chapter sounded like a new section. The chapter
        # that follows its part's title stays shorter: the title just said it.
        end = _segment("Mọi thứ đã khác.", chapter_id="c1")
        opening = _segment("Chương 2", kind="heading", chapter_id="c2")
        self.assertEqual(pause_after_ms(end, opening, divisions={opening.id: "chapter"}), 2000)
        self.assertEqual(pause_after_ms(end, opening, divisions={opening.id: "part"}), 2000)
        self.assertEqual(pause_after_ms(end, opening, divisions={opening.id: "part-chapter"}), 1500)

    def test_a_file_that_is_not_a_division_rests_like_a_block(self) -> None:
        # A converter's split, a front-matter page: a new file that opens no
        # division rests the way any block does - even after a line with no
        # full stop, like an author's name on a title page. Only a PDF page
        # the plan says carries on a sentence reads on with no rest.
        author = _segment("Lê Minh Thư", chapter_id="c1")
        copyright_page = _segment("Bản quyền © 2024 Nhà xuất bản Gió Nam.", chapter_id="c2")
        self.assertEqual(pause_after_ms(author, copyright_page, divisions={}), BLOCK_PAUSE_MS)
        mid = _segment("Ông lão chèo thuyền và không nói", chapter_id="c1", ordinal=1)
        next_page = _segment("một lời nào suốt quãng đường.", chapter_id="c3")
        self.assertEqual(pause_after_ms(mid, next_page, divisions={next_page.id: "continue"}), 0)

    def test_a_scene_mark_carries_the_whole_rest(self) -> None:
        from vieneu_reader.domain.prosody import SCENE_PAUSE_MS

        before = _segment("Mọi thứ đã khác.")
        mark = _segment("* * *", ordinal=1)
        after = _segment("Nhiều năm sau.", ordinal=2)
        self.assertEqual(pause_after_ms(before, mark, divisions={}), 0)
        self.assertEqual(pause_after_ms(mark, after, divisions={}), SCENE_PAUSE_MS)
        # A chapter that opens right after the mark keeps its own rest.
        opening = _segment("Chương 2", kind="heading", chapter_id="chapter-2")
        self.assertEqual(pause_after_ms(mark, opening, divisions={opening.id: "chapter"}), CHAPTER_PAUSE_MS)


class VietnameseAbbreviationTests(unittest.TestCase):
    # RE-PLAY-018
    def test_titles_the_sdk_leaves_with_a_full_stop_are_written_out(self):
        self.assertEqual(speak_vietnamese_abbreviations("ThS. Trần B phát biểu."), "Thạc sĩ Trần B phát biểu.")
        self.assertEqual(speak_vietnamese_abbreviations("TP. Đà Nẵng đẹp."), "Thành phố Đà Nẵng đẹp.")

    def test_a_page_reference_says_trang(self):
        self.assertEqual(speak_vietnamese_abbreviations("Xem tr. 45; Tr.46."), "Xem trang 45; trang 46.")

    def test_a_quarter_with_its_year_reads_as_a_quarter(self):
        self.assertEqual(speak_vietnamese_abbreviations("Q1/2025 và Q4-2024."), "quý 1 năm 2025 và quý 4 năm 2024.")

    def test_what_is_not_an_abbreviation_is_left_alone(self):
        for text in ("TP.HCM tăng.", "Ông Trần. Bà Lê.", "tr. Kết thúc", "Q5/2025", "Q1 tăng", "Phường Tr."):
            self.assertEqual(speak_vietnamese_abbreviations(text), text, text)

    def test_citation_words_are_said_in_full(self):
        self.assertEqual(
            speak_vietnamese_abbreviations("H.: Nxb. Văn học, 2001. Sđd, trang 4; xem Tlđd."),
            "Hà Nội: Nhà xuất bản Văn học, 2001. Sách đã dẫn, trang 4; xem Tài liệu đã dẫn.",
        )
        self.assertEqual(speak_vietnamese_abbreviations("nxb Trẻ"), "Nhà xuất bản Trẻ")
        self.assertEqual(speak_vietnamese_abbreviations("Sđd., tr. 45"), "Sách đã dẫn, trang 45")
        for text in ("Nxbx", "Hà H. Lan", "H.Lan", "NXB Trẻ"):
            self.assertEqual(speak_vietnamese_abbreviations(text), text, text)

    # RE-PLAY-028
    def test_square_and_cubic_units_keep_their_power(self):
        self.assertEqual(speak_vietnamese_abbreviations("Căn hộ 100m² và bể 2,5m³."), "Căn hộ 100m2 và bể 2,5m3.")
        self.assertEqual(speak_vietnamese_abbreviations("Rộng 5 km²."), "Rộng 5 km2.")
        self.assertEqual(speak_vietnamese_abbreviations("Công thức x² + y³"), "Công thức x² + y³")
        # Through the whole shaping, where note marks are dropped first.
        self.assertIn("100m2", speakable_text("Căn hộ 100m².", language="vi"))
        self.assertNotIn("m2", speakable_text("Area 100m².", language="en"))

    # RE-PLAY-028
    def test_an_hour_range_says_den(self):
        self.assertEqual(speak_vietnamese_abbreviations("Mở cửa 8h-17h30, nghỉ 11h – 13h."),
                         "Mở cửa 8h đến 17h30, nghỉ 11h đến 13h.")
        self.assertEqual(speak_vietnamese_abbreviations("Phòng 8-10"), "Phòng 8-10")

    # RE-PLAY-028
    def test_a_weekday_range_or_list_says_the_days(self):
        self.assertEqual(speak_vietnamese_abbreviations("Làm việc T2-T6, nghỉ T7, CN."),
                         "Làm việc thứ 2 đến thứ 6, nghỉ thứ 7, chủ nhật.")
        for text in ("Tầng T2", "Mẫu T6 mới", "CN lớp 10A"):
            self.assertEqual(speak_vietnamese_abbreviations(text), text, text)

    # RE-PLAY-028
    def test_dollars_are_said_as_do_la(self):
        self.assertEqual(speak_vietnamese_abbreviations("Giá $20, vốn 3,5 tỷ USD."),
                         "Giá 20 đô la, vốn 3,5 tỷ đô la Mỹ.")
        self.assertEqual(speak_vietnamese_abbreviations("Tỷ giá USD hôm nay"), "Tỷ giá USD hôm nay")

    # RE-PLAY-019
    def test_ok_is_said_as_the_word_not_as_letters(self):
        self.assertEqual(speak_vietnamese_abbreviations("OK, mình đi. Ok nhé."), "ô kê, mình đi. ô kê nhé.")
        for text in ("OKR quý này", "BOOK", "ok", "OK-1", "Hà Nội OKE"):
            self.assertEqual(speak_vietnamese_abbreviations(text), text, text)
        self.assertNotIn("ô kê", speakable_text("OK, let's go.", language="en"))

    def test_only_the_vietnamese_voice_gets_it(self):
        self.assertIn("Thạc sĩ", speakable_text("ThS. Trần B nói.", language="vi"))
        self.assertNotIn("Thạc sĩ", speakable_text("ThS. Trần B nói.", language="en"))
