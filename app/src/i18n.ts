/** Strings ported verbatim from the Qt shell's ui/i18n.py - the wording was
 * already reviewed there (de-bias rounds included); this file only changes
 * the container, never the words. */

export type Language = "vi" | "en";

export const TEXT = {
  "translation.short": ["Dịch", "Translate"],
  "translation.active": ["Bật · {language}", "On · {language}"],
  "translation.off": ["Tắt", "Off"],
  "translation.open_settings": ["Cài đặt dịch", "Translation settings"],
  "translation.mode_hint": ["Nghe nội dung bằng ngôn ngữ bạn chọn. Chọn nơi áp dụng bên dưới.", "Hear text in your chosen language. Choose where it applies below."],
  "translation.source_scan": ["Quét đọc", "Read a selection"],
  "translation.source_scan_hint": ["Đoạn bạn chọn trong app khác.", "Text you select in other apps."],
  "translation.source_paste": ["Dán nội dung", "Pasted text"],
  "translation.source_library": ["Thư viện", "Library"],
  "translation.source_library_hint": ["Dịch từng chương khi đọc, hiện bản dịch dưới mỗi đoạn và lưu trên máy để lần sau không dịch lại.", "Translates each chapter as you read, shows it under each paragraph, and keeps it on this Mac so it is never translated twice."],
  "translation.book_translating": ["Đang dịch chương… {done}/{total}", "Translating the chapter… {done}/{total}"],
  "translation.source_paste_hint": ["Dịch cả bài trước khi đọc. Bài dài cần thêm thời gian.", "Translates the whole text first. Long text takes longer."],
  "translation.options": ["Tuỳ chọn dịch", "Translation options"],
  "translation.voice_hint": ["Chỉ hiển thị giọng {language} có trên máy.", "Only installed {language} voices are shown."],
  "translation.choose_voice": ["Chọn giọng đọc", "Choose a voice"],
  "translation.next_selection": ["Áp dụng cho lần đọc tiếp theo. Đọc lại lịch sử dùng bản dịch đã lưu.", "Applies to your next reading. History replays its saved translation."],
  "translation.title": ["Dịch trước khi đọc", "Translate before reading"],
  "translation.enable": ["Dịch trước khi đọc", "Translate before reading"],
  "translation.scope": ["Áp dụng cho Quét đọc và Dán nội dung, tuỳ bạn bật. Sách giữ nguyên ngôn ngữ.", "Applies to Read a selection and Pasted text, as you choose. Books keep their language."],
  "translation.private": ["Dịch và đọc trên máy. Bản gốc và bản dịch chỉ lưu trong Lịch sử trên máy này, nếu bạn để bật.", "Translate and speak on this Mac. Original and translation are kept only in History on this Mac, while it is on."],
  "translation.provider": ["Bộ dịch", "Translator"],
  "translation.provider_auto": ["Tự chọn (ReadEase nếu đã tải, nếu không thì Apple)", "Automatic (ReadEase once downloaded, otherwise Apple)"],
  "translation.provider_readease": ["Bộ dịch ReadEase (trên máy)", "ReadEase translator (on this Mac)"],
  "translation.from": ["Ngôn ngữ gốc", "Source language"],
  "translation.to": ["Dịch và đọc sang", "Translate and read in"],
  "translation.auto": ["Tự nhận diện", "Detect automatically"],
  "translation.model": ["Mô hình trên máy", "Model on this Mac"],
  "translation.choose_model": ["Chọn mô hình…", "Choose a model…"],
  "translation.voice": ["Giọng đọc bản dịch", "Translation voice"],
  "translation.checking": ["Đang kiểm tra…", "Checking…"],
  "translation.refresh": ["Kiểm tra lại", "Check again"],
  "translation.translating": ["Đang dịch… Bạn có thể bấm Dừng để huỷ.", "Translating… Press Stop to cancel."],
  "translation.original": ["Bản gốc", "Original"],
  "translation.translated": ["Bản dịch · {language}", "Translation · {language}"],
  "translation.apple_requires_26": ["Apple Translation cần macOS 26 trở lên. Tải Bộ dịch ReadEase trong Giọng đọc & mô hình → Dịch.", "Apple Translation needs macOS 26 or later. Download the ReadEase translator in Voices & models → Translation."],
  "translation.packages_missing": ["Chưa có gói dịch của Apple. Tải gói trong Cài đặt hệ thống → Cài đặt chung → Ngôn ngữ & Vùng → Ngôn ngữ dịch, rồi kiểm tra lại.", "Apple language packs are missing. Download them in System Settings → General → Language & Region → Translation Languages, then check again."],
  "translation.voice_missing": ["Tải giọng trên máy cho ngôn ngữ đích trong Giọng đọc & mô hình.", "Download an on-device voice for the target language in Voices & models."],
  "translation.local_unavailable": ["Không kết nối được bộ dịch trên máy. Mở Ollama hoặc LM Studio và bật máy chủ của nó, rồi thử lại.", "Cannot reach the translator on this Mac. Open Ollama or LM Studio and turn on its server, then try again."],
  "translation.model_missing": ["Chưa có mô hình phù hợp trên máy. Tải hoặc nạp mô hình trong Ollama/LM Studio, rồi chọn tại đây.", "No suitable local model. Download or load a model in Ollama/LM Studio, then select it here."],
  "translation.ollama_hint": ["Dùng Ollama đang chạy trên máy này. Chỉ chọn mô hình đã tải trong Ollama; ReadEase không tải mô hình cho Ollama.", "Uses Ollama running on this Mac. Choose a model already downloaded in Ollama; ReadEase does not download Ollama models."],
  "translation.lmstudio_hint": ["Bật máy chủ (Local Server) trong LM Studio và nạp mô hình cần dùng.", "Turn on Local Server in LM Studio and load your model."],
  "translation.language_unknown": ["Không nhận diện được ngôn ngữ. Chọn ngôn ngữ gốc trong cài đặt dịch.", "Could not detect the language. Choose a source language in translation settings."],
  "translation.language": ["Bộ dịch chưa hỗ trợ cặp ngôn ngữ này.", "This language pair is not supported by the translator."],
  "translation.invalid_output": ["Bộ dịch trả về nội dung trống hoặc chưa hoàn tất. Chọn model khác hoặc thử đoạn ngắn hơn.", "The translator returned empty or incomplete text. Choose another model or a shorter passage."],
  "translation.text_limit": ["Mỗi lần dịch tối đa 6.000 ký tự. Chọn một đoạn ngắn hơn.", "Translate up to 6,000 characters at a time. Select a shorter passage."],
  "translation.timeout": ["Dịch mất quá lâu. Thử đoạn ngắn hơn hoặc model khác.", "Translation timed out. Try a shorter passage or another model."],
  "translation.export_busy": ["Chờ xuất sách nói xong trước khi dịch và đọc.", "Wait for audiobook export to finish before translating and reading."],
  "translation.translator_missing": ["Chưa tải bộ dịch ReadEase. Tải trong Giọng đọc & mô hình → Dịch.", "The ReadEase translator is not downloaded. Get it in Voices & models → Translation."],
  "translation.failed": ["Không dịch được đoạn này. Kiểm tra bộ dịch và thử lại.", "Could not translate this passage. Check the translator and retry."],
  "translation.save_failed": ["Không tải hoặc lưu được cài đặt dịch. Bấm Kiểm tra lại để tải cài đặt đã lưu.", "Could not load or save translation settings. Check again to reload saved preferences."],

  "aria.workspace": ["Khu vực làm việc", "Work area"],
  "aria.language": ["Ngôn ngữ", "Language"],
  "aria.close": ["Đóng", "Close"],
  "nav.home": ["Đọc", "Read"],
  "nav.tools": ["Công cụ", "Tools"],
  "nav.settings": ["Cài đặt", "Settings"],
  "settings.voice_title": ["Giọng đọc", "Voice"],
  "home.empty_title": ["Bạn muốn đọc gì?", "What would you like to read?"],
  "home.empty_hint": ["Mở tài liệu, nhập hoặc dán nội dung, hay quét một đoạn chữ để bắt đầu.", "Open a document, type or paste text, or read a selection to begin."],
  "home.open_file": ["Mở tài liệu", "Open a document"],
  "home.file_hint": ["Chọn hoặc thả sách, tài liệu vào đây: EPUB, PDF, Word, RTF, ODT, Markdown, HTML, TXT.", "Choose or drop a book or document here: EPUB, PDF, Word, RTF, ODT, Markdown, HTML, TXT."],
  "home.paste": ["Nhập hoặc dán nội dung", "Type or paste text"],
  "home.paste_hint": ["Đọc văn bản bạn nhập hoặc sao chép.", "Read text you type or copy."],
  "home.scan_hint": ["Chọn chữ trong ứng dụng khác và dùng phím tắt.", "Select text in another app and use the shortcut."],
  "home.drop": ["Thả để mở và đọc", "Drop to open and read"],
  "home.file_types": ["Chọn sách hoặc tài liệu: EPUB, PDF, Word, RTF, ODT, Markdown, HTML hoặc TXT.", "Choose a book or document: EPUB, PDF, Word, RTF, ODT, Markdown, HTML or TXT."],
  "files.filter_name": ["Sách và tài liệu", "Books and documents"],
  "home.recent": ["Gần đây", "Recent"],
  "home.document": ["Tài liệu", "Document"],
  "home.session": ["Trong phiên này", "This session"],
  "home.draft": ["Bản đang dán", "Current draft"],
  "home.today": ["Hôm nay", "Today"],
  "home.yesterday": ["Hôm qua", "Yesterday"],
  "home.days_ago": ["{days} ngày trước", "{days} days ago"],
  "home.saved": ["Lịch sử", "History"],
  "home.translated": ["Bản dịch · {language}", "Translation · {language}"],
  "home.open_recent": ["Mở lại {title}", "Reopen {title}"],
  "home.loading": ["Đang tải nội dung gần đây…", "Loading recent content…"],
  "home.settings": ["Cài đặt đọc", "Reading settings"],
  "home.reading": ["Đang đọc", "Reading now"],
  "home.paused": ["Đã tạm dừng", "Paused"],
  "home.resume": ["Tiếp tục", "Resume"],
  "home.open_content": ["Mở nội dung", "Open content"],
  "nav.library": ["Thư viện", "Library"],
  "nav.paste": ["Dán nội dung", "Paste text"],
  "nav.external": ["Quét đọc", "Read a selection"],
  "nav.transfer": ["Chuyển ghi chú", "Move notes"],
  "sidebar.label": ["Cột bên", "Side column"],
  "sidebar.open": ["Mở cột bên (⌥⌘S)", "Show the side column (⌥⌘S)"],
  "sidebar.close": ["Thu cột bên (⌥⌘S)", "Hide the side column (⌥⌘S)"],
  "sidebar.resize": ["Kéo để đổi bề rộng · kéo hẳn vào để thu gọn · bấm đúp về mặc định", "Drag to resize · drag all the way in to fold · double-click to reset"],
  "sidebar.pull": ["Kéo ra hoặc bấm đúp để mở cột bên", "Drag out or double-click to show the side column"],
  "sidebar.lists": ["Danh sách của tài liệu", "The document's lists"],
  "sidebar.notes_tab": ["Ghi chú", "Notes"],
  "sidebar.search_tab": ["Tìm", "Search"],
  "paste.description": [
    "Không thêm vào thư viện. Đoạn bạn đọc được giữ trong Lịch sử trên máy này (tắt được).",
    "Not added to your library. What you read is kept in History on this Mac (you can turn it off).",
  ],
  "paste.placeholder": ["Dán hoặc gõ nội dung cần nghe…", "Paste or type what you want to hear…"],
  "paste.empty_hint": ["⌘V để dán · tối đa 100.000 ký tự · đoạn văn được giữ nguyên khi đọc.", "⌘V to paste · up to 100,000 characters · paragraphs are kept as you read."],
  "paste.recent": ["Gần đây", "Recent"],
  "paste.clear": ["Xoá nội dung", "Clear"],
  "paste.over_limit": ["Nội dung dài hơn giới hạn - hãy bớt lại rồi đọc.", "Longer than the limit - trim it, then read."],
  "paste.read": ["Đọc nội dung", "Read text"],
  "paste.count": ["{count} / {limit} ký tự", "{count} / {limit} characters"],
  "audiobook.title": ["Xuất sách nói…", "Export audiobook…"],
  "audiobook.voice": ["Giọng đọc", "Voice"],
  "audiobook.rate": ["Tốc độ", "Speed"],
  "audiobook.format": ["Định dạng", "Format"],
  "audiobook.range": ["Phạm vi chương", "Chapter range"],
  "audiobook.from": ["Từ chương", "From chapter"],
  "audiobook.to": ["Đến chương", "To chapter"],
  "audiobook.save": ["Chọn nơi lưu và xuất", "Choose location and export"],
  "audiobook.background": ["Xuất ngầm khi bạn xem sách hoặc thu nhỏ cửa sổ. Giữ ReadEase mở và máy thức; phát âm thanh sẽ chờ xuất xong.", "Exports in the background while you browse or minimise the window. Keep ReadEase open and your Mac awake; playback waits until export finishes."],
  "audiobook.background_short": ["Bạn có thể xem sách hoặc thu nhỏ cửa sổ. Phát âm thanh sẽ chờ xuất xong.", "You can browse or minimise the window. Playback waits until export finishes."],
  "audiobook.local_only": ["Chọn một giọng đã tải trên máy trong Cài đặt giọng đọc. Xuất sách chưa hỗ trợ giọng API.", "Choose a downloaded on-device voice in Voice settings. Audiobook export does not support API voices yet."],
  "audiobook.range_error": ["Chương kết thúc phải nằm sau hoặc trùng chương bắt đầu.", "The last chapter must be at or after the first chapter."],
  "audiobook.synthesising": ["Đang tạo giọng · {done}/{total} đoạn", "Generating voice · {done}/{total} parts"],
  "audiobook.generating": ["Đang tạo giọng…", "Generating voice…"],
  "audiobook.update_wait": ["Chờ xuất âm thanh xong trước khi cài bản mới hoặc khởi động lại.", "Wait for the audio export to finish before installing or restarting."],
  "audiobook.normalising": ["Đang chuẩn hoá âm lượng…", "Normalising loudness…"],
  "audiobook.encoding": ["Đang ghi sách nói M4B…", "Writing the M4B audiobook…"],
  "audiobook.cancelling": ["Đang huỷ và dọn tệp tạm…", "Cancelling and clearing temporary files…"],
  "audiobook.cancelled": ["Đã huỷ xuất. Tệp có sẵn được giữ nguyên.", "Export cancelled. Existing files are unchanged."],
  "audiobook.done": ["Đã lưu sách nói · ~{minutes} phút", "Audiobook saved · ~{minutes} min"],
  "audiobook.busy": ["Đang xuất âm thanh. Chờ xuất xong hoặc huỷ trước khi đọc.", "An audio export is running. Wait for it to finish or cancel before playing."],
  "audiobook.elapsed": ["Đã chạy {time}", "Elapsed {time}"],
  "audiobook.quit_title": ["Âm thanh đang được xuất", "An audio export is running"],
  "audiobook.quit_body": ["Tiếp tục xuất, hoặc huỷ xuất rồi thoát ReadEase?", "Keep exporting, or cancel the export and quit ReadEase?"],
  "audiobook.keep": ["Tiếp tục xuất", "Keep exporting"],
  "audiobook.quit": ["Huỷ xuất và thoát", "Cancel export and quit"],
  "export.action": ["Xuất âm thanh", "Export audio"],
  "export.starting": ["Đang chuẩn bị giọng…", "Preparing the voice…"],
  "export.progress": ["Đang xuất {done}/{total}", "Exporting {done}/{total}"],
  "export.cancel": ["Huỷ", "Cancel"],
  "export.done": ["Đã lưu ~{minutes} phút âm thanh và phụ đề", "Saved ~{minutes} min of audio and subtitles"],
  "export.reveal": ["Hiện trong Finder", "Show in Finder"],
  "export.review": ["Nghe lại từng câu", "Review sentences"],
  "review.title": ["Nghe lại từng câu", "Review sentences"],
  "review.caption": [
    "Nghe từng câu đúng như trong file. Câu nào chưa ưng, bấm Đọc lại để có một bản khác, rồi Ghi lại file.",
    "Listen to each sentence as it is in the file. Say again the ones you do not like, then save the file.",
  ],
  "review.caption_fixed": [
    "Nghe từng câu đúng như trong file. Giọng này đọc mỗi lần như nhau, hoặc là giọng trả phí, nên không đọc lại từng câu.",
    "Listen to each sentence as it is in the file. This voice says a sentence the same way every time, or bills for it, so sentences are not said again here.",
  ],
  "review.play": ["Nghe câu {number}", "Play sentence {number}"],
  "review.stop": ["Dừng câu {number}", "Stop sentence {number}"],
  "review.retake": ["Đọc lại", "Say again"],
  "review.retaking": ["Đang đọc…", "Saying…"],
  "review.retake_aria": ["Đọc lại câu {number}", "Say sentence {number} again"],
  "review.changed": ["bản mới", "new take"],
  "review.pending": ["{count} câu có bản mới, chưa ghi vào file", "{count} sentences have a new take, not yet in the file"],
  "review.saved": ["File đang khớp với các câu bên trên", "The file matches the sentences above"],
  "review.save": ["Ghi lại file", "Save file"],
  "review.saving": ["Đang ghi…", "Saving…"],
  "review.done": ["Xong", "Done"],
  "player.voice": ["Giọng", "Voice"],
  "player.speed": ["Tốc độ", "Speed"],
  "player.play": ["Đọc", "Read"],
  "player.pause": ["Tạm dừng", "Pause"],
  "player.resume": ["Tiếp tục", "Resume"],
  "player.stop": ["Dừng", "Stop"],
  "player.transport": ["Điều khiển lượt đọc", "Reading controls"],
  "reader.back": ["Quay lại thư viện", "Back to library"],
  "reader.open_failed": [
    "Không mở được tài liệu này. Tài liệu vẫn còn trong thư viện - lần này ứng dụng chưa đọc được nội dung.",
    "This document would not open. It is still in your library - the app just could not read it this time.",
  ],
  "reader.toc_title": ["Mục lục", "Contents"],
  "reader.toc_hide": ["Ẩn mục lục", "Hide contents"],
  "reader.toc_show": ["Hiện mục lục", "Show contents"],
  "reader.text_smaller": ["Chữ nhỏ hơn", "Smaller text"],
  "reader.text_larger": ["Chữ lớn hơn", "Larger text"],
  "reader.settings": ["Cài đặt đọc", "Reading settings"],
  "reader.search": ["Tìm trong tài liệu", "Search in document"],
  "reader.search_placeholder": ["Tìm từ hoặc câu…", "Find a word or phrase…"],
  "reader.search_hint": ["Gõ ít nhất 2 chữ. Không cần dấu.", "Type at least 2 characters."],
  "reader.search_none": ["Không thấy trong tài liệu này.", "Nothing in this document."],
  "reader.search_count": ["{n} kết quả", "{n} {n|result|results}"],
  "reader.search_capped": ["Hiện {n} kết quả đầu - gõ rõ hơn để thu hẹp.", "Showing the first {n} - type more to narrow down."],
  "settings.text_size_level": ["Cỡ chữ - mức {n}/{total}", "Text size - level {n} of {total}"],
  "settings.appearance": ["Giao diện", "Appearance"],
  "settings.light": ["Sáng", "Light"],
  "settings.dark": ["Tối", "Dark"],
  "settings.system": ["Theo máy", "System"],
  "settings.layout": ["Bố cục", "Layout"],
  "settings.pages": ["Trang", "Pages"],
  "settings.scroll": ["Cuộn", "Scroll"],
  "settings.customize": ["Tuỳ chỉnh", "Customize"],
  "settings.line_spacing": ["Giãn dòng", "Line spacing"],
  "settings.margins": ["Lề", "Margins"],
  "settings.spacing_tight": ["Chặt", "Tight"],
  "settings.spacing_normal": ["Vừa", "Normal"],
  "settings.spacing_loose": ["Thoáng", "Loose"],
  "settings.margin_tight": ["Hẹp", "Narrow"],
  "settings.margin_normal": ["Vừa", "Medium"],
  "settings.margin_loose": ["Rộng", "Wide"],
  "settings.columns": ["Số cột", "Columns"],
  "settings.columns_auto": ["Tự động", "Auto"],
  "settings.columns_pages_only": ["Chỉ dùng được khi đọc theo trang.", "Only applies when reading in pages."],
  "settings.justify": ["Canh đều hai bên", "Justify text"],
  "settings.bold": ["Chữ đậm", "Bold text"],
  "settings.reset": ["Đặt lại mặc định", "Reset to defaults"],
  "reader.follow": ["Về chỗ đang đọc", "Back to reading position"],
  "reader.page_of": ["Trang {page}/{total}", "Page {page} of {total}"],
  "reader.page_info": ["Vị trí đang đọc", "Where you are"],
  "player.resume_goto": ["Bấm để tới chỗ này", "Go to this passage"],
  "player.play_resume": ["Đọc tiếp", "Continue"],
  "player.play_start": ["Đọc từ đầu", "Read from the start"],
  "player.hint_click": ["Rê chuột vào đoạn văn, bấm ▶ để đọc từ đó", "Hover a paragraph, press ▶ to read from there"],
  "player.reading_book": ["Đang đọc: {title}", "Reading: {title}"],
  "player.reading_paste": ["Đang đọc nội dung đã dán", "Reading the pasted text"],
  "player.paused_state": ["Đã tạm dừng", "Reading paused"],
  "player.reading_external": ["Đang đọc phần đã quét", "Reading the scanned selection"],
  "player.return": ["Quay lại", "Go back"],
  /* "Còn ~N phút" (HIG 3.24): a forecast, never finer than a minute, and
     always with its "~". The scope phrase in front is the cost panel's own
     (`cost.scope_*`), so the two never name the same thing two ways. */
  "remaining.under_minute": ["dưới 1 phút", "under a minute"],
  "remaining.minutes": ["{minutes} phút", "{minutes} min"],
  "remaining.hours": ["{hours} giờ {minutes} phút", "{hours} h {minutes} min"],
  "remaining.hours_even": ["{hours} giờ", "{hours} h"],
  "remaining.left": ["còn ~{time}", "~{time} left"],
  "remaining.scoped": ["{scope} · còn ~{time}", "{scope} · ~{time} left"],
  "aria.theme_to_light": ["Chuyển sang nền sáng", "Switch to light"],
  "aria.theme_to_dark": ["Chuyển sang nền tối", "Switch to dark"],
  "notes.empty": ["Tài liệu này chưa có highlight nào.", "Nothing marked in this document yet."],
  "notes.remove_failed": [
    "Chưa xoá được ghi chú này - nó vẫn còn nguyên.",
    "That note could not be removed - it is still here.",
  ],
  "notes.kind_highlight": ["Highlight", "Highlight"],
  "notes.kind_note": ["Highlight kèm ghi chú", "Highlight with a note"],
  "notes.remove": ["Xoá", "Delete"],
  "highlight.toolbar": ["Tô màu và ghi chú", "Highlight and note"],
  "highlight.style_1": ["Tô xanh lá", "Highlight green"],
  "highlight.style_2": ["Tô xanh dương", "Highlight blue"],
  "highlight.style_3": ["Tô vàng", "Highlight yellow"],
  "highlight.style_4": ["Tô hồng", "Highlight pink"],
  "highlight.style_5": ["Tô tím", "Highlight purple"],
  "highlight.note": ["Ghi chú", "Add note"],
  "highlight.remove": ["Xoá đoạn tô", "Remove highlight"],
  "highlight.failed": ["Chưa lưu được - thử lại.", "Not saved - try again."],
  "notes.copy_markdown": ["Sao chép Markdown", "Copy as Markdown"],
  "notes.copied": ["Đã sao chép", "Copied"],
  "notes.copy_failed": ["Không sao chép được", "Could not copy"],
  "notes.remove_confirm": ["Xoá hẳn, đồng bộ lại cũng không quay về?", "Delete for good, even on a re-sync?"],
  "notes.open": ["Highlight và ghi chú", "Highlights and notes"],
  "notes.count": ["{count} highlight", "{count} {count|highlight|highlights}"],
  "reader.note_edit": ["Sửa ghi chú", "Edit this note"],
  "reader.note_placeholder": ["Ghi chú của bạn…", "Your note…"],
  "reader.note_save": ["Lưu", "Save"],
  "reader.note_cancel": ["Huỷ", "Cancel"],
  "reader.note_save_failed": [
    "Chưa lưu được ghi chú - nội dung cũ vẫn còn nguyên.",
    "The note could not be saved - the old one is still here.",
  ],
  "reader.note_gone": [
    "Highlight này không còn nữa, nên ghi chú không lưu được. Bôi đen lại đoạn đó và ghi chú lần nữa.",
    "That highlight is gone, so the note could not be saved. Highlight the passage again and add the note once more.",
  ],
  "voices.title": ["Danh sách giọng đọc", "Voices"],
  "voices.caption": ["Nghe thử, rồi bật những giọng bạn muốn đổi nhanh khi đang đọc.", "Listen, then switch on the voices you want to swap between while reading."],
  "voices.manage": ["Quản lý giọng…", "Manage voices…"],
  "voices.in_use": ["đang dùng", "in use"],
  "voices.preview": ["Nghe thử", "Preview"],
  "voices.stop_preview": ["Dừng nghe thử", "Stop preview"],
  "voices.preview_while_reading": ["Đang đọc nên không nghe thử được - máy đọc mỗi lúc một giọng.", "No preview while reading - the engine speaks one thing at a time."],
  "voices.in_switcher": ["Đưa {name} vào danh sách đổi nhanh", "Keep {name} in the quick switcher"],
  // The star beside the switch (HIG 3.13, owner 25/09): its name stays put
  // and aria-pressed says whether it is on; the tip says what a press does.
  "voices.favorite": ["Yêu thích {name}", "Favorite {name}"],
  "voices.favorite_add": ["Yêu thích: đưa giọng này lên đầu danh sách", "Favorite: list this voice first"],
  "voices.favorite_remove": ["Bỏ yêu thích", "Remove from favorites"],
  "voices.group_favorites": ["Yêu thích", "Favorites"],
  "voices.marked": ["Đã chọn {count} giọng để đổi nhanh.", "{count} {count|voice|voices} marked for quick switching."],
  "voices.paid": ["Trả phí", "Paid"],
  /* The banknote says WHICH voices bill; this says that pressing "Nghe thử"
     is itself one of the presses that bills (owner, 10/09). "Chưa tới $0,01"
     is arithmetic, not a hedge: the sample sentences are capped at 90
     characters, and 90 characters comes to under a cent on every price in
     the table - pinned at both ends, by `a_preview_of_any_sample...` in
     tests/speech/test_external_estimate.py and by the sample-length test in
     app/tests/i18n.test.ts. */
  "voices.paid_preview": [
    "Nghe thử tốn chưa tới $0,01 mỗi lần, trừ vào trần chi tiêu. Nghe lại thì miễn phí.",
    "Previews cost under $0.01 each, taken off your ceiling. Listening again is free.",
  ],
  "voices.pick": ["Chọn giọng…", "Pick a voice…"],
  "voices.picker": ["Chọn giọng", "Choose a voice"],
  "voices.picker_search": ["Tìm giọng", "Search voices"],
  "voices.picker_none": ["Không có giọng nào khớp", "No matching voice"],
  "voices.search": ["Tìm giọng…", "Search voices…"],
  "voices.filter_all_providers": ["Tất cả nhà cung cấp", "All providers"],
  "voices.filter_all": ["Tất cả", "All"],
  "voices.filter_all_engines": ["Mọi engine", "All engines"],
  "voices.gender_all": ["Tất cả giới tính", "All genders"],
  /* Said rather than left to be inferred. A voice nobody has labelled is not
     a match for either filter, so filtering by Nam hides all thirteen OpenAI
     voices at once - and the panel then reads as "OpenAI has no male
     voices", which is not what happened (owner asked exactly that, 10/09). */
  /* Terse on purpose (owner, 11/09): one line where the box allows, and
     still all three facts - how many, whose silence it is, where to look. */
  "voices.gender_unknown": [
    "{count} giọng nhà cung cấp chưa ghi nam/nữ - chọn \"Tất cả giới tính\" để thấy.",
    "{count} {count|voice carries|voices carry} no male/female label from the provider - pick \"All genders\" to see {count|it|them}.",
  ],
  "voices.gender_male": ["Nam", "Male"],
  "voices.gender_female": ["Nữ", "Female"],
  // The words the VieNeu SDK describes a preset with - gender, region,
  // style - shown in the reader's language. In Vietnamese "Nam" is both
  // "male" and "the South", so the region carries its noun; four of the
  // twenty-three voices read as "Nam · Nam" without it (owner's screenshot,
  // 13/09). The SDK string itself is untouched: the male/female filter
  // reads the raw first word.
  "voices.region_north": ["miền Bắc", "Northern"],
  "voices.region_south": ["miền Nam", "Southern"],
  "voices.region_central": ["miền Trung", "Central"],
  "voices.region_us": ["giọng Mỹ", "American"],
  "voices.style_natural": ["Phong cách tự nhiên", "Natural"],
  "voices.style_natural_voice": ["Giọng đọc tự nhiên", "Natural voice"],
  "voices.style_storytelling": ["Phong cách kể chuyện", "Storytelling"],
  "voices.style_news": ["Phong cách tin tức", "News"],
  "voices.style_reading": ["Phong cách đọc truyện", "Read-aloud"],
  // Each VoxCPM2 voice's character, the label's second field.
  "voices.trait_deep_unhurried": ["Trầm ấm, chậm rãi", "Deep, unhurried"],
  "voices.trait_old_storyteller_m": ["Ông cụ kể chuyện", "Elderly storyteller"],
  "voices.trait_newsreader": ["Phát thanh viên", "Newsreader"],
  "voices.trait_deep_mysterious": ["Trầm, bí ẩn", "Deep, mysterious"],
  "voices.trait_young_calm": ["Trẻ, trầm tĩnh", "Young, calm"],
  "voices.trait_southern_accent": ["Giọng miền Nam", "Southern accent"],
  "voices.trait_young_witty": ["Trẻ, hài hước", "Young, witty"],
  "voices.trait_warm_gentle": ["Ấm áp, dịu dàng", "Warm, gentle"],
  "voices.trait_old_storyteller_f": ["Bà kể chuyện", "Grandmother storyteller"],
  "voices.trait_young_gentle": ["Trẻ, dịu dàng", "Young, gentle"],
  "voices.trait_young_cheerful": ["Trẻ, vui tươi", "Young, cheerful"],
  "voices.speaks_vi": ["Tiếng Việt", "Vietnamese"],
  "voices.speaks_en": ["Tiếng Anh", "English"],
  "voices.group_local": ["Trên máy", "On this Mac"],
  // A voice group under the engine that speaks it; the engine's name stays as is.
  "voices.engine_local": ["{engine} · Trên máy", "{engine} · On this Mac"],
  "voices.engine_api": ["{engine} · API trả phí", "{engine} · Paid API"],
  "voices.no_match": [
    "Không có giọng nào khớp \"{query}\".",
    "No voice matches \"{query}\".",
  ],
  "voices.no_filter_match": [
    "Không có giọng nào khớp bộ lọc này.",
    "No voice matches these filters.",
  ],
  "voices.source_api": ["API", "API"],
  "key.set": ["Đã có khoá", "Key saved"],
  "key.set_voices": ["Đã có khoá · {count} giọng", "Key saved · {count} {count|voice|voices}"],
  "key.unset": ["Chưa có khoá", "No key yet"],
  "key.add": ["Thêm khoá", "Add key"],
  "key.change": ["Đổi khoá", "Change key"],
  "key.save": ["Lưu", "Save"],
  "key.cancel": ["Huỷ", "Cancel"],
  "key.placeholder": ["Dán khoá vào đây", "Paste the key here"],
  "key.local_only": [
    "Khoá nằm trên máy này, quyền 0600, và không bao giờ được gửi đi đâu ngoài chính nhà cung cấp đó.",
    "The key stays on this Mac at 0600, and never goes anywhere but that provider.",
  ],
  "key.checking": ["Đang kiểm…", "Checking…"],
  "key.refused": [
    "Khoá này chưa dùng được - nhà cung cấp không trả về giọng nào.",
    "That key does not work yet - the provider returned no voices.",
  ],
  /* The same refusals as a reading's (voiceerr.*), said where the key is
     typed: the next step is this form, not the voice settings or the read
     button (27/09). */
  "key.refused_bad_key": [
    "Nhà cung cấp từ chối khoá này. Kiểm tra lại rồi dán lại vào đây.",
    "The provider refused this key. Check it and paste it here again.",
  ],
  "key.refused_rate_limit": [
    "Gửi hơi nhanh. Đợi một chút rồi bấm Lưu lại.",
    "Too fast for them. Wait a moment and press Save again.",
  ],
  "key.refused_network": [
    "Không nối được tới nhà cung cấp - chưa tốn gì cả. Kiểm tra mạng rồi bấm Lưu lại.",
    "Could not reach the provider - nothing was charged. Check the connection and press Save again.",
  ],
  "cost.title": ["Giọng trả phí", "Paid voice"],
  "cost.open": ["Chi phí và phạm vi", "Cost and scope"],
  "cost.measuring": ["Đang tính…", "Working it out…"],
  /* The figure is a CEILING for the whole scope, not the cost of this one
     press: a click on a paragraph carries the same scope and can start
     anywhere inside it. Saying "tối đa" is what makes the number true for
     every way of starting a reading (owner chose this, 04/09). */
  "cost.at_most": ["tối đa {usd}", "up to {usd}"],
  /* And where the figure is NOT arithmetic. OpenAI's current model bills
     tokens of the audio it generates, which nothing here can count off the
     text, so the number rests on an assumed reading pace. "Tối đa" would be
     a promise this app cannot keep; "khoảng" is what it can say. */
  "cost.about": ["khoảng {usd}", "about {usd}"],
  "cost.unavailable": ["chưa có giá", "no price yet"],
  "cost.failed": [
    "Chưa tính được giá cho giọng này, nên nút đọc còn khoá - sẽ không có chuyện tiêu tiền mà chưa biết bao nhiêu.",
    "The price for this voice could not be worked out, so the read button stays locked - no spending before you know the sum.",
  ],
  "cost.scope": ["Đọc tới đâu", "How far to read"],
  "cost.scope_chapters": ["{count} chương", "{count} chapters"],
  "cost.scope_one": ["Chương này", "This chapter"],
  "cost.scope_all": ["Hết tài liệu", "To the end"],
  "cost.detail": [
    "Nhiều nhất {chars} ký tự · {chapters} chương · giá tham khảo {date}",
    "At most {chars} characters · {chapters} {chapters|chapter|chapters} · price quoted {date}",
  ],
  "cost.detail_text": [
    "{chars} ký tự · giá tham khảo {date}",
    "{chars} characters · price quoted {date}",
  ],
  "cost.units": ["≈ {units} {unit}", "≈ {units} {unit}"],
  /* Takes the place of the unit line for a voice whose provider bills
     something the text cannot be counted into. */
  "cost.estimated": [
    "Model này tính theo token của âm thanh sinh ra, không theo ký tự - nên con số trên là ước lượng, không phải mức trần. Hoá đơn thật nằm ở trang của nhà cung cấp.",
    "This model bills tokens of the audio it generates, not characters - so the figure above is an estimate, not a ceiling. The real bill is on the provider's own page.",
  ],
  "cost.unit_characters": ["ký tự", "characters"],
  "cost.unit_credits": ["credit", "credits"],
  "cost.budget": ["Dừng lại khi đã tiêu", "Stop once spent"],
  "cost.budget_off": ["Không đặt trần", "No ceiling"],
  "cost.spent": ["Phiên này đã tiêu {usd}", "Spent this session: {usd}"],
  "cost.free": ["Giọng trên máy - không tốn gì.", "The voice on this Mac - it costs nothing."],
  /* A voice id carries the model it was made with, and ids outlive models:
     a book remembers the voice it was last read with. When that model is no
     longer one this app can price, it cannot be capped or metered either -
     so it is refused rather than read, and the reader is told which of their
     choices to make again. */
  "voiceerr.unknown_model": [
    "Giọng này thuộc một model không còn được cung cấp nữa, nên app không tính được tiền cho nó. Hãy chọn lại một giọng khác.",
    "This voice belongs to a model the app no longer offers, so it cannot price the reading. Pick another voice.",
  ],
  /* The provider itself went away (OpenAI turns off every speech model on
     6 January 2027; the app stopped offering it 14/12). Named, so the reader
     knows it is not their key or their money, and told where to go. */
  "voiceerr.provider_retired": [
    "OpenAI ngừng cung cấp giọng đọc từ 6/1/2027 nên app đã gỡ giọng này. Hãy chọn một giọng ElevenLabs hoặc giọng trên máy.",
    "OpenAI stops offering its reading voices on 6 January 2027, so the app no longer has this one. Pick an ElevenLabs voice or a voice on this Mac.",
  ],
  "voiceerr.no_key": [
    "Chưa có khoá cho giọng này. Thêm khoá trong phần giọng đọc, hoặc chọn giọng trên máy.",
    "No key for this voice yet. Add one in the voice settings, or pick the voice on this Mac.",
  ],
  "voiceerr.bad_key": [
    "Nhà cung cấp từ chối khoá này. Kiểm tra lại khoá trong phần giọng đọc.",
    "The provider refused this key. Check it in the voice settings.",
  ],
  "voiceerr.quota": [
    "Tài khoản bên đó đã hết lượt. Nạp thêm, hoặc đọc tiếp bằng giọng trên máy.",
    "That account is out of credit. Top it up, or carry on with the voice on this Mac.",
  ],
  "voiceerr.rate_limit": [
    "Gửi hơi nhanh. Đợi một chút rồi đọc tiếp.",
    "Too fast for them. Wait a moment and read on.",
  ],
  "voiceerr.network": [
    "Không nối được tới nhà cung cấp - chưa tốn gì cả. Kiểm tra mạng rồi bấm đọc lại, hoặc đọc bằng giọng trên máy.",
    "Could not reach the provider - nothing was charged. Check the connection and press read again, or read with the voice on this Mac.",
  ],
  "voiceerr.provider_down": [
    "Nhà cung cấp đang lỗi bên họ. Thử lại sau, hoặc dùng giọng trên máy.",
    "The provider is broken on their side. Try later, or use the voice on this Mac.",
  ],
  "voiceerr.refused": [
    "Nhà cung cấp từ chối đoạn này. Thử đoạn ngắn hơn, hoặc đọc bằng giọng khác.",
    "The provider refused this passage. Try a shorter one, or another voice.",
  ],
  /* Split out of `refused` on 10/09. That sentence blames the PASSAGE, and
     for a voice that has been deleted from the reader's own provider account
     the passage is fine - they would go and re-read their paragraph looking
     for what upset anybody. Two situations wore one sentence, and only one
     of them was theirs to act on. */
  "voiceerr.voice_gone": [
    "Giọng này không còn ở bên nhà cung cấp nữa - có thể nó đã bị xoá khỏi tài khoản. Mở danh sách giọng đọc và chọn giọng khác.",
    "This voice is not at the provider any more - it may have been deleted from the account. Open the voice list and pick another.",
  ],
  /* Also split out of `refused` on 10/09, and deliberately not `quota`:
     the free tier is barred, not spent, so "hết lượt" would send somebody
     to top up an account that still has every credit it started with. The
     provider's own help page names the usual cause [fetched 2026-09-10]. */
  "voiceerr.account_blocked": [
    "Nhà cung cấp đã chặn tài khoản miễn phí này - thường là do dùng VPN hoặc chung mạng với một tài khoản khác. Đổi mạng, nâng lên gói trả phí, hoặc đọc bằng giọng trên máy.",
    "The provider has blocked this free account - usually a VPN, or an address shared with another account. Change network, move to a paid plan, or read with the voice on this Mac.",
  ],
  /* Either local model can say this: a voice remembered from before its
     model was removed, or before it was ever fetched. The sentence names
     the one place both downloads live. */
  "voiceerr.model_missing": [
    "Mô hình của giọng này chưa có trên máy. Tải trong Giọng đọc & mô hình, hoặc chọn giọng khác.",
    "This voice's model is not on this Mac yet. Download it under Voices & models, or pick another voice.",
  ],
  "voiceerr.budget": [
    "Đã chạm trần chi tiêu bạn đặt. Nâng trần trong phần chi phí, hoặc đọc bằng giọng trên máy.",
    "You have hit the ceiling you set. Raise it under cost, or read with the voice on this Mac.",
  ],
  "voices.unavailable": [
    "Chưa lấy được danh sách giọng đọc - không phải máy này không có giọng nào.",
    "The voice list could not be fetched - this is not the same as having no voices.",
  ],
  // Both slots hold the SAME sentence on purpose: this is not a label to
  // be translated, it is the Vietnamese utterance a voice auditions
  // with. Which of the two samples a voice gets is `sampleLanguage()`'s
  // decision, not the interface's.
  "voices.sample": ["Tôi sẽ đọc tài liệu cho bạn nghe bằng giọng này.", "Tôi sẽ đọc tài liệu cho bạn nghe bằng giọng này."],
  "voices.sample_en": [
    "I will read your documents aloud in this voice.",
    "I will read your documents aloud in this voice.",
  ],
  "voices.filters": ["Lọc danh sách", "Filter the list"],
  "voices.language": [
    "Tài liệu này đọc bằng",
    "This document is read in",
  ],
  "voices.language_vi": ["Tiếng Việt", "Vietnamese"],
  "voices.language_en": ["Tiếng Anh", "English"],
  // What the dot on an option means. A suggestion, not a correction: the
  // reader's choice stands until they tap the other one.
  "voices.language_suggested": [
    "{name}: nội dung tài liệu đọc ra thứ tiếng này",
    "{name} - the document's own text reads as this",
  ],
  "voices.filter_language": ["Giọng cho", "Made for"],
  "voices.switch": ["Đổi giọng", "Change voice"],
  "player.settings_open": ["Cài đặt giọng đọc", "Voice settings"],
  "reader.prev_page": ["Trang trước", "Previous page"],
  "reader.next_page": ["Trang sau", "Next page"],
  "reader.figure_unavailable": ["Không mở được hình này.", "This image could not be loaded."],
  "reader.figure_label": ["Hình {n}", "Figure {n}"],
  "reader.figure_open": ["Xem ảnh lớn", "View larger"],
  "reader.figure_close": ["Đóng ảnh", "Close image"],
  "player.previous": ["Trước", "Previous"],
  "player.next": ["Sau", "Next"],
  "toolbar.open": ["Mở sách hoặc tài liệu", "Open a book or document"],
  "library.description": [
    "PDF phải có lớp văn bản - bản scan chưa đọc được.",
    "A PDF needs a text layer - a scanned copy cannot be read yet.",
  ],
  "library.imported": ["Đã thêm tài liệu vào thư viện.", "Document added to the library."],
  "library.duplicate": [
    "Tài liệu này đã có trong thư viện.",
    "This document is already in the library.",
  ],
  "library.importing": ["Đang nhập tài liệu…", "Importing…"],
  // Several books at once, from the picker or a drop: one line, both
  // counts, so a re-dropped folder says what it did and what it skipped.
  "library.imported_many": [
    "Đã thêm {added} tài liệu; {existing} đã có sẵn trong thư viện.",
    "Added {added} {added|document|documents}; {existing} already in the library.",
  ],
  // The overlay while something is dragged over the window. It says what
  // the drop will do - how many books are in hand - so nobody has to drop
  // to find out, and it says when nothing in hand is a book.
  "library.drop_hint": ["Thả tệp để nhập tài liệu", "Drop the file to import it"],
  "library.drop_many": ["Thả để thêm {count} tài liệu vào thư viện", "Drop to add {count} documents to the library"],
  "library.drop_anywhere": ["Thả vào bất cứ đâu trong cửa sổ này.", "Drop anywhere in this window."],
  "library.drop_none": ["Chỉ nhận sách và tài liệu chữ", "Only books and text documents can be added"],
  "library.drop_none_hint": ["Nhận EPUB, PDF, Word, RTF, ODT, Markdown, HTML và TXT.", "EPUB, PDF, Word, RTF, ODT, Markdown, HTML and TXT can be added."],
  // On the empty shelf and on the open button: the second door, named, so
  // it is found without anybody having to try dragging first.
  "library.drop_invite": ["Hoặc kéo sách, tài liệu từ Finder thả vào cửa sổ này.", "Or drag books and documents from Finder into this window."],
  "library.import_failed_some": [
    "Đã thêm {added} tài liệu; {failed} tệp không nhập được. {error}",
    "Added {added} {added|document|documents}; {failed} could not be imported. {error}",
  ],
  "library.chapter_count": ["{count} chương", "{count} {count|chapter|chapters}"],
  "library.in_progress": ["Đang đọc dở", "In progress"],
  "library.progress": ["Đã đọc {percent}%", "{percent}% read"],
  "library.at_chapter": ["Đang ở: {chapter}", "At: {chapter}"],
  "library.open_book": ["Mở {title}", "Open {title}"],
  "library.remove": ["Xoá", "Remove"],
  // What is and is not lost. The file the book was imported from is never
  // the app's to delete; and since schema v2 the reader's decisions about
  // its highlights (deleted for good, notes in their own words) outlive
  // the book, so a re-import finds them in force - the promise
  // `notes.remove_confirm` makes holds across a removal too.
  "library.remove_confirm": [
    "Xoá khỏi thư viện? Tệp gốc trên máy vẫn còn; vị trí đang đọc sẽ mất.",
    "Remove from the library? The original file stays on this Mac; the reading position is lost.",
  ],
  "library.remove_keep": ["Giữ lại", "Keep"],
  "library.removed": ["Đã xoá khỏi thư viện.", "Removed from the library."],
  // A row the engine cannot decode any more. It keeps its place so the
  // person can act on it; the line names the state, the hint names the
  // next step (the file itself is fine - importing it again heals the row).
  "library.damaged": ["Dữ liệu tài liệu bị hỏng", "Document data is damaged"],
  "library.damaged_hint": [
    "Xoá rồi nhập lại tệp gốc.",
    "Remove it, then import the original file again.",
  ],
  "library.damaged_open": ["Xoá {title}", "Remove {title}"],
  "library.load_failed": [
    "Không mở được thư viện. Tài liệu trên máy KHÔNG bị xoá - ứng dụng chỉ chưa đọc được danh sách.",
    "Could not open the library. Nothing on this Mac was deleted - the app just could not read the list.",
  ],
  "library.from_apple_books": ["Từ Apple Books · còn cặp nối, đồng bộ ghi chú sẽ tìm đúng bản này", "From Apple Books - still paired, so a note sync finds this copy"],
  "library.apple_books": ["Từ Apple Books", "From Apple Books"],
  "apple.title": ["Tài liệu trong Apple Books", "Items in Apple Books"],
  "apple.one_way": [
    "Một chiều: chỉ đọc từ Apple Books, không ghi ngược lại.",
    "One way: read from Apple Books, never written back.",
  ],
  "apple.search": ["Tìm theo tên, hoặc gõ \"drm\", \"ghi chú\"…", "Search by title, or type \"drm\", \"highlights\"…"],
  "apple.no_match": ["Không có mục nào khớp.", "Nothing matches."],
  "apple.sync_count": ["Đồng bộ {count} mục", "Sync {count} {count|item|items}"],
  "apple.nothing_to_do": ["Mọi thứ đã đồng bộ.", "Everything is in sync."],
  "apple.ready_summary": ["{importable} nhập được · {linked} đã có · {blocked} không nhập được", "{importable} to import · {linked} in library · {blocked} blocked"],
  "apple.sync_all": ["Đồng bộ tất cả", "Sync everything"],
  "apple.import_options": ["Tuỳ chọn nhập", "Import options"],
  "apple.import_only": ["Chỉ nhập tài liệu", "Document only"],
  "apple.import_highlights": ["Nhập kèm highlight", "With highlights"],
  "apple.import_notes": ["Nhập kèm ghi chú", "With notes"],
  "apple.import_both": ["Nhập kèm highlight và ghi chú", "With highlights and notes"],
  "apple.sync_options": ["Đồng bộ ghi chú", "Sync highlights"],
  "apple.sync_highlights": ["Chỉ highlight", "Highlights only"],
  "apple.sync_notes_only": ["Chỉ ghi chú", "Notes only"],
  "apple.sync_both": ["Highlight và ghi chú", "Highlights and notes"],
  "apple.default": ["mặc định", "default"],
  "apple.highlights": ["{count} ghi chú", "{count} {count|highlight|highlights}"],
  "apple.status_linked": ["Đã có trong thư viện", "In the library"],
  "apple.paired": ["Ghép với: {title}", "Paired with: {title}"],
  "apple.status_encrypted": ["Có DRM, không sao chép được", "Encrypted, cannot be copied"],
  "apple.status_too_large": ["Quá lớn (trên 200 MB)", "Too large (over 200 MB)"],
  "apple.status_missing": ["Không thấy tệp", "File not found"],
  "apple.working": ["{done}/{total} · {title}", "{done}/{total} · {title}"],
  "apple.summary": [
    "Đã nhập {imported} tài liệu · {matched} ghi chú khớp · {unmatched} không tìm thấy trong tài liệu",
    "{imported} {imported|document|documents} imported · {matched} {matched|highlight|highlights} matched · {unmatched} not found in the text",
  ],
  "apple.empty": ["Apple Books chưa có mục nào.", "Apple Books has nothing yet."],
  "apple.error.not_permitted": [
    "macOS chưa cho ReadEase đọc Apple Books. Bật Full Disk Access cho ReadEase, rồi mở lại ReadEase.",
    "macOS has not let ReadEase read Apple Books. Turn on Full Disk Access for ReadEase, then reopen it.",
  ],
  "apple.access_line": ["Cần Full Disk Access để đọc Apple Books.", "Full Disk Access is needed to read Apple Books."],
  "apple.open_access": ["Mở Cài đặt", "Open Settings"],
  "apple.drag_hint": ["Kéo ReadEase vào danh sách", "Drag ReadEase into the list"],
  "apple.access_ok": ["Đã cấp quyền.", "Access granted."],
  "apple.relaunch_reading": ["Đang đọc. Khởi động lại sẽ dừng.", "A reading is playing. Relaunching stops it."],
  "apple.relaunch_export": ["Đang xuất file. Khởi động lại khi xong.", "An export is running. Relaunch when it ends."],
  "apple.error.encrypted": ["Mục này có DRM, không sao chép được.", "This item is encrypted and cannot be copied."],
  "apple.error.too_large": ["Tệp này quá lớn để nhập.", "This file is too large to import."],
  "apple.error.book_gone": ["Mục này không còn trong Apple Books.", "This item is no longer in Apple Books."],
  "apple.error.book_missing": ["Không thấy tệp của mục này.", "This item's file could not be found."],
  "apple.error.not_in_library": ["Nhập tài liệu trước rồi mới đồng bộ ghi chú.", "Import the document first, then sync its highlights."],
  "external.steps": [
    "1. Mở ứng dụng có phần chữ bạn muốn nghe.\n2. Bôi đen đúng phần đó.\n3. Nhấn phím tắt; ReadEase sẽ đọc mà không đưa cửa sổ này lên trước.",
    "1. Open whatever app has the text you want to hear.\n2. Select exactly that text.\n3. Press the shortcut; ReadEase reads it without bringing this window forward.",
  ],
  "external.shortcut": ["Phím tắt", "Keyboard shortcut"],
  "external.floating_controller": ["Hiện điều khiển nổi khi đọc bên ngoài", "Show floating controls when reading outside ReadEase"],
  "external.floating_error": ["Chưa lưu được tuỳ chọn điều khiển nổi. Hãy thử lại.", "Could not save the floating controls preference. Try again."],
  "external.permission_note": [
    "Lần đầu, macOS cần cho phép ReadEase gửi lệnh sao chép trong ứng dụng bạn đang dùng.",
    "The first time, macOS must let ReadEase send the copy command in the app you are using.",
  ],
  "external.permission_granted": [
    "Đã có quyền Trợ năng.",
    "Accessibility permission granted.",
  ],
  "external.permission_restart": [
    "Bật xong là dùng được ngay. Nếu phím tắt vẫn không đọc, thoát ReadEase rồi mở lại.",
    "It works as soon as it is granted. If the shortcut still does not read, quit ReadEase and reopen it.",
  ],
  "external.open_settings": ["Mở Cài đặt quyền", "Open permission settings"],
  "external.history_clear": ["Xoá lịch sử", "Clear history"],
  // Paste and scan history kept on this Mac (RE-HIST-001…004).
  "history.title": ["Lịch sử", "History"],
  "history.paste_title": ["Lịch sử dán đọc", "Pasted text history"],
  "history.scan_title": ["Lịch sử quét đọc", "Selection history"],
  "history.caption": ["Lưu chữ và bản dịch trên máy này, không lưu âm thanh. Không gửi đi đâu.", "Text and translations are kept on this Mac only, never audio. Nothing is sent anywhere."],
  "history.keep": ["Lưu lịch sử", "Keep history"],
  "history.days": ["Giữ trong", "Keep for"],
  "history.days_n": ["{days} ngày", "{days} days"],
  "history.days_forever": ["Tới khi bạn xoá", "Until you delete them"],
  "history.empty": ["Chưa có gì. Đoạn bạn đọc sẽ hiện ở đây.", "Nothing yet. What you read appears here."],
  "history.off": ["Đang tắt lưu lịch sử. Bật lên để giữ lại các đoạn đã đọc.", "History is off. Turn it on to keep what you read."],
  "history.open": ["Mở lại {title}", "Open {title} again"],
  "history.delete": ["Xoá {title} khỏi lịch sử", "Delete {title} from history"],
  "history.clear_all": ["Xoá toàn bộ lịch sử", "Delete all history"],
  "history.clear_confirm": ["Xoá hẳn lịch sử dán và quét trên máy này?", "Delete all paste and scan history on this Mac?"],
  "external.history_clear_confirm": ["Xoá hẳn các đoạn đã quét, cả trong Lịch sử trên máy?", "Delete every scanned passage, including History on this Mac?"],
  "history.button": ["Lịch sử", "History"],
  "external.history_empty": [
    "Chưa có gì. Đoạn bạn quét sẽ hiện ở đây; khi Lịch sử đang bật, chúng được giữ trên máy này.",
    "Nothing yet. What you read appears here; while History is on, it is kept on this Mac.",
  ],
  "external.replay": ["Nghe lại phần đã chọn", "Read the selection again"],
  "external.open_text": ["Xem toàn văn", "Show the whole passage"],
  "external.read_from_here": ["Đọc từ đoạn này", "Read from this part"],
  "external.focus_one": ["Xem riêng đoạn này", "Show only this passage"],
  "external.focus_back": ["Về danh sách", "Back to the list"],
  "external.parts_loading": ["Đang mở nội dung…", "Opening the passage..."],
  "status.permission_required": [
    "ReadEase cần quyền Trợ năng để gửi lệnh sao chép tới ứng dụng bạn đang dùng. Hãy bật ReadEase trong Cài đặt hệ thống > Quyền riêng tư & Bảo mật > Trợ năng rồi thử lại.",
    "ReadEase needs Accessibility permission to send the copy command. Enable ReadEase under System Settings > Privacy & Security > Accessibility, then try again.",
  ],
  "status.no_selection": [
    "Không tìm thấy nội dung đang chọn. Hãy bôi đen phần muốn nghe rồi nhấn phím tắt đọc.",
    "No selection found. Select the text you want to hear, then press the shortcut.",
  ],
  "status.unsupported_source": [
    "Không quét đọc được từ cửa sổ này. Hãy chuyển sang ứng dụng có phần chữ bạn muốn nghe rồi thử lại.",
    "This window cannot be read from. Switch to the app with the text you want, then try again.",
  ],
  "status.concealed_source": [
    "Phần đang chọn được đánh dấu là nội dung bí mật nên ReadEase không đọc.",
    "The selection is marked concealed, so ReadEase will not read it.",
  ],
  "status.clipboard_restore_failed": [
    "ReadEase không xác nhận được đã trả lại clipboard nên đã dừng trước khi đọc. Nếu bạn vừa copy thứ gì, copy lại; rồi bôi đen và nhấn phím tắt lần nữa.",
    "ReadEase could not confirm your clipboard was put back, so it stopped before reading. If you had just copied something, copy it again; then select and press the shortcut once more.",
  ],
  "status.unavailable": [
    "Phím tắt quét đọc chưa sẵn sàng. Hãy mở lại ReadEase.",
    "The read-selection shortcut is not ready. Reopen ReadEase.",
  ],
  "external.shortcut_change": ["Đổi phím tắt", "Change shortcut"],
  "external.shortcut_recording": ["Nhấn tổ hợp phím mới…", "Press the new combination…"],
  "external.shortcut_hint": [
    "Giữ ít nhất một trong Control, Option hoặc Command rồi nhấn một phím. Nhấn Esc để giữ nguyên phím tắt cũ.",
    "Hold at least one of Control, Option or Command, then press a key. Press Esc to keep the current shortcut.",
  ],
  "external.shortcut_taken": [
    "Không đăng ký được phím tắt này; macOS hoặc ứng dụng khác đang dùng nó. Hãy chọn tổ hợp khác.",
    "This shortcut could not be registered; macOS or another app is using it. Pick a different combination.",
  ],
  /* Two languages, each with a model of its own, so the section is about
     the models rather than the quality of one of them. The sentences that
     send somebody here ("Cài đặt › Mô hình đọc") name it the same way. */
  "model.in_use": ["Đang dùng", "In use"],
  // After the size on the Standard row of an 8 GB Mac: about 0.4 GB lighter, reads as fast.
  "model.low_memory_hint": ["Hợp máy 8 GB", "Suits 8 GB Macs"],
  "model.use_build": ["Dùng bản này", "Use this build"],
  "model.cancel": ["Hủy tải", "Cancel download"],
  "model.cancelled": ["Đã huỷ tải. Bản đang dùng giữ nguyên.", "Download cancelled. The build in use is unchanged."],
  "model.cancelled_kept": ["Đã huỷ tải. Hãy chọn bản dùng trong Thư viện giọng.", "Download cancelled. Choose a build under Voice libraries."],
  "model.cancelled_none": ["Đã huỷ tải. Chưa có bản VieNeu nào dùng được.", "Download cancelled. No VieNeu build is ready yet."],
  "model.none_ready": ["Chưa có bản VieNeu nào dùng được.", "No VieNeu build is ready yet."],
  "model.choose_build": ["Hãy chọn bản dùng trong Thư viện giọng.", "Choose a build under Voice libraries."],
  "model.preparing": ["Đang tải giọng đọc…", "Downloading the voice…"],
  "model.restarting": ["Đang khởi động lại giọng đọc…", "Restarting the voice…"],
  /* Two models, one per language, each downloaded on request: the settings
     row is where somebody chooses which languages this Mac reads. */
  "model.download": ["Tải", "Download"],
  "model.english_downloading": ["Đang tải giọng đọc tiếng Anh…", "Downloading the English voice…"],
  // The VoxCPM2 voices' own section: fourteen voices, both languages.
  "model.voxcpm_unsupported": ["Cần Mac chip Apple và 16 GB bộ nhớ", "Needs Apple silicon and 16 GB of memory"],
  "model.voxcpm_no_runtime": ["Chưa có cho máy này", "Not available on this Mac yet"],
  "model.voxcpm_downloading": ["Đang tải giọng VoxCPM2…", "Downloading the VoxCPM2 voices…"],
  "model.remove": ["Xóa", "Remove"],
  "model.resume": ["Tải tiếp", "Resume"],
  "model.left": ["Còn {size}", "{size} left"],
  "model.restore_failed": [
    "Chưa đặt lại được bản VieNeu đang dùng. Hãy chọn lại trong Thư viện giọng.",
    "Could not switch back to the VieNeu build in use. Choose it again under Voice libraries.",
  ],
  "model.partial": ["Tải chưa xong · {size} đã về máy", "Download unfinished · {size} on this Mac"],
  // RE-VOICE-019: one list of the libraries on this Mac, and the confirm before any Remove (RE-VOICE-020).
  "voicelib.title": ["Thư viện giọng", "Voice libraries"],
  "voicelib.used": ["{size} trên máy", "{size} on this Mac"],
  "voicelib.meta": ["{count} giọng · {size}", "{count} {count|voice|voices} · {size}"],
  "voicelib.meta_here": ["{count} giọng · {size} trên máy", "{count} {count|voice|voices} · {size} on this Mac"],
  "voicelib.meta_fetch": ["{count} giọng · tải {size}", "{count} {count|voice|voices} · {size} to download"],
  "voicelib.fetch_size": ["tải {size}", "{size} to download"],
  "voicelib.download": ["Tải", "Download"],
  "voicelib.removing": ["Đang xóa…", "Removing…"],
  "voicelib.switch_failed": [
    "Không chuyển được sang bản kia, nên chưa xóa.",
    "Could not switch to the other build, so nothing was removed.",
  ],
  "voicelib.not_removed": ["Chưa xóa xong. Thử lại sau.", "Could not finish removing. Try again later."],
  "voicelib.busy": ["Chờ việc đang chạy xong", "Wait for the current task to finish"],
  "voicelib.name_fp32": ["VieNeu Cao nhất", "VieNeu Highest"],
  "voicelib.name_int8": ["VieNeu Tiêu chuẩn", "VieNeu Standard"],
  "voicelib.build_fp32": ["Cao nhất", "Highest"],
  "voicelib.build_int8": ["Tiêu chuẩn", "Standard"],
  "voicelib.cancel": ["Hủy", "Cancel"],
  "voicelib.remove_title": ["Xóa {name}?", "Remove {name}?"],
  "voicelib.remove_frees": ["Trả lại {size}.", "Frees {size}."],
  "voicelib.remove_lost": ["{count} giọng sẽ không dùng được.", "{count} {count|voice|voices} will no longer be available."],
  "voicelib.remove_spare": ["Giọng VieNeu sẽ đọc bằng bản {build}.", "VieNeu voices will read with the {build} build."],
  "voicelib.remove_in_use": ["Đang dùng: {voices}.", "In use: {voices}."],
  "voicelib.remove_last": [
    "Sau khi xóa, máy chưa đọc được gì cho tới khi tải lại.",
    "After this, nothing on this Mac can read until you download again.",
  ],
  "voicelib.use_selected": ["giọng đang chọn", "selected voice"],
  "voicelib.use_translation": ["giọng dịch", "translation voice"],
  "voicelib.use_favorite": ["yêu thích", "favourite"],
  "voicelib.use_books": ["{count} cuốn sách", "{count} {count|book|books}"],
  "voicelib.use_more": ["và {count} giọng khác", "and {count} more"],
  "transfer.title": [
    "Xem trước rồi chuyển ghi chú sang bản kia",
    "Preview your notes, then move them to the other copy",
  ],
  "transfer.description": [
    "Sao lưu trước khi ghi; không đụng bản nguồn.",
    "Backed up before writing; the source copy is untouched.",
  ],
  "transfer.pick_book": ["Chọn tài liệu…", "Choose a document…"],
  "transfer.source": ["Lấy ghi chú từ", "Take notes from"],
  "transfer.target": ["Chuyển sang", "Move them to"],
  "transfer.preview": ["Xem trước", "Preview"],
  "transfer.swap": ["Đảo hai bản", "Swap the two copies"],
  "transfer.change_books": ["Chọn tài liệu khác", "Choose different documents"],
  "transfer.pick_two": ["Chọn hai bản khác nhau để xem trước.", "Pick two different copies to preview."],
  "transfer.kind_note": ["Ghi chú", "Note"],
  "transfer.kind_highlight": ["Đoạn bôi màu", "Highlight"],
  "transfer.no_text": ["(không có chữ kèm theo)", "(no text attached)"],
  "transfer.verdict_same": ["Chuyển được nguyên vẹn", "Carries over as-is"],
  "transfer.verdict_review": ["Chương này khác nhau", "That chapter differs"],
  "transfer.verdict_already": ["Đã có ở bản kia", "Already in the other copy"],
  "transfer.count": ["Sẽ chép {count} mục.", "{count} {count|item|items} would be copied."],
  "transfer.truncated": ["Đang hiện {shown} mục đầu.", "Showing the first {shown}."],
  "transfer.left_out": [
    "{count} mục còn lại không được chép.",
    "The other {count} {count|is|are} not copied.",
  ],
  "transfer.copy": ["Chép sang", "Copy across"],
  "transfer.confirm_title": ["Chép ghi chú sang bản kia?", "Copy notes across?"],
  "transfer.confirm_body": [
    "ReadEase sẽ chép {count} mục sang “{book}”. Cuốn nguồn giữ nguyên, và bản sao lưu dữ liệu Apple Books được tạo trước khi ghi.",
    "ReadEase will copy {count} {count|item|items} into “{book}”. The book {count|it|they} came from is left untouched, and your Apple Books data is backed up before anything is written.",
  ],
  "transfer.confirm_icloud": [
    "Nếu bạn bật đồng bộ iCloud cho Apple Books, các ghi chú này sẽ xuất hiện trên những thiết bị khác.",
    "If iCloud syncing is on for Apple Books, these notes will appear on your other devices too.",
  ],
  "transfer.keep": ["Chưa chép", "Not yet"],
  "outcome.copied": [
    "Đã chép {count} mục sang “{book}”. Mở Apple Books để kiểm tra.",
    "Copied {count} {count|item|items} into “{book}”. Open Apple Books to check {count|it|them}.",
  ],
  "outcome.no_notes": [
    "Cuốn này chưa có ghi chú hay đoạn bôi màu nào trong Apple Books.",
    "This book has no notes or highlights in Apple Books yet.",
  ],
  "outcome.all_already_there": [
    "Cả {count} mục đều đã có ở bản kia, không còn gì để chép.",
    "The {count} {count|item is|items are} already in the other copy; there is nothing to copy.",
  ],
  "outcome.already_there": [
    "Những ghi chú này đã có sẵn ở bản kia rồi, nên không chép thêm gì.",
    "These notes are already in the other copy, so nothing was copied.",
  ],
  "outcome.books_open": [
    "Apple Books đang mở nên chưa chép được. Hãy thoát Apple Books rồi thử lại.",
    "Apple Books is open, so nothing was copied. Quit Apple Books and try again.",
  ],
  "outcome.backup_failed": [
    "Không tạo được bản sao lưu nên ReadEase không ghi gì cả.",
    "The backup could not be made, so ReadEase wrote nothing.",
  ],
  "outcome.copy_failed": [
    "Không chép được; dữ liệu Apple Books giữ nguyên như trước. Bản sao lưu ở {path}.",
    "Nothing was copied and your Apple Books data is exactly as it was. The backup is at {path}.",
  ],
  "outcome.unsupported": [
    "Không thấy thư viện ghi chú của Apple Books trên máy này. Mở Apple Books một lần, đăng nhập iCloud nếu dùng, rồi thử lại.",
    "The Apple Books notes library is not on this Mac. Open Apple Books once, sign in to iCloud if you use it, then try again.",
  ],
  "noteserr.not_permitted": [
    "ReadEase chưa được phép đọc thư mục Apple Books. Cấp quyền trong Cài đặt hệ thống rồi mở lại mục này.",
    "ReadEase has not been allowed to read the Apple Books folder. Grant access in System Settings, then open this tab again.",
  ],
  "noteserr.ambiguous": [
    "Apple Books đang có nhiều mục trùng mã cho bản này, nên chưa chọn được chắc chắn. Hãy mở lại Apple Books rồi thử lại.",
    "Apple Books lists more than one entry under this book's id, so it cannot be chosen safely. Reopen Apple Books and try again.",
  ],
  "noteserr.book_gone": [
    "Mục này không còn trong thư viện Apple Books. Mở lại mục này để làm mới.",
    "That book is no longer in the Apple Books library. Reopen this tab to refresh.",
  ],
  /* First run: nothing on this Mac can read yet. The same rows as the hub,
     in a frame, and a way into the library whatever was chosen - nobody is
     made to download any one model (owner, 15/09). */
  "setup.title": ["Chọn cách đọc để bắt đầu", "Choose how to read, to begin"],
  "setup.description": [
    "Tải mô hình về máy một lần để đọc offline, hoặc dùng giọng API bằng khoá của bạn. Đổi bất cứ lúc nào trong Giọng đọc & mô hình.",
    "Download a model once to read offline, or use API voices on your own key. Change it any time under Voices & models.",
  ],
  "setup.enter": ["Bắt đầu đọc", "Start reading"],
  /* The hub on the home screen: what this Mac reads, by language, and how
     to add to it (owner, 15/09: "một nơi thống kê để user quản lý và tải
     model hoặc nhập API"). */
  "hub.title": ["Giọng đọc & mô hình", "Voices & models"],
  "hub.local": ["{engines} trên máy · {count} giọng", "{engines} on this Mac · {count} {count|voice|voices}"],
  "hub.api_voices": ["API · {count} giọng", "API · {count} {count|voice|voices}"],
  "hub.how_to_read": ["Tải mô hình về máy, hoặc nhập khoá API bên dưới.", "Download a model, or add an API key below."],
  "hub.section_api": ["Giọng API", "API voices"],
  "hub.api_note": [
    "Giọng API đọc được cả hai thứ tiếng, tính phí theo khoá của bạn.",
    "API voices read both languages, billed to your own key.",
  ],
  "hub.manage": ["Quản lý…", "Manage…"],
  "hub.section_translation": ["Dịch", "Translation"],
  "hub.translate_using_auto": ["Tự chọn · đang dùng {provider}", "Automatic · using {provider}"],
  "hub.translator_name": ["Bộ dịch ReadEase", "ReadEase translator"],
  "hub.translator_build": ["Bộ dịch ReadEase · 1,1 GB", "ReadEase translator · 1.1 GB"],
  "hub.translator_hint": ["Dịch Anh ↔ Việt ngay trên máy, không cần gói Apple hay app khác.", "English ↔ Vietnamese on this Mac, with no Apple packs or other apps."],
  "hub.translator_ready": ["Đã tải về máy này", "Downloaded to this Mac"],
  "hub.translator_downloading": ["Đang tải bộ dịch…", "Downloading the translator…"],
  "hub.translate_ready": ["Dịch được", "Can translate"],
  "hub.translate_unready": ["Chưa dịch được", "Cannot translate yet"],
  "hub.translate_using": ["Bộ dịch đang chọn: {provider}", "Chosen translator: {provider}"],
  "hub.translate_apple_ready": ["Có gói Anh ↔ Việt trên máy", "English ↔ Vietnamese packs on this Mac"],
  "hub.translate_apple_packs": ["Thiếu gói Anh ↔ Việt. Tải trong Cài đặt hệ thống → Cài đặt chung → Ngôn ngữ & Vùng → Ngôn ngữ dịch.", "English ↔ Vietnamese packs missing. Download them in System Settings → General → Language & Region → Translation Languages."],
  "hub.translate_local_models": ["{count} model trên máy", "{count} {count|model|models} on this Mac"],
  "hub.translate_local_empty": ["Đang chạy, chưa có model nào", "Running, with no models yet"],
  "hub.translate_local_off": ["Chưa mở", "Not open"],
  "hub.translate_note": ["Dịch luôn chạy trên máy này. Bộ dịch ReadEase là Hy-MT2 của Tencent, tải một lần. Ollama và LM Studio chỉ hiện ở đây khi bạn đang mở hoặc đã chọn.", "Translation always runs on this Mac. The ReadEase translator is Tencent's Hy-MT2, downloaded once. Ollama and LM Studio show here only while open or chosen."],
  /* The settings panel asks the language first, then shows that language's
     voices and models (owner, 15/09). */
  "settings.language": ["Ngôn ngữ đọc", "Reading language"],
  "settings.language_content": [
    "{name}: nội dung đang mở là thứ tiếng này",
    "{name} - the text in front of you reads as this",
  ],
  "settings.no_voice": ["Chưa có giọng {language} trên máy này.", "No {language} voice on this Mac yet."],
  "settings.no_voice_hint": [
    "Tải mô hình về máy, hoặc nhập khoá API trong Giọng đọc & mô hình.",
    "Download the model, or add an API key under Voices & models.",
  ],
  "settings.sources": ["Mô hình & API", "Models & API"],
  /* The two rows under Speed that shape how a document SOUNDS (owner,
     16/09): the chime between chapters, and how much of a footnote is
     read. Each subtitle states the rule the choice sets (HIG 5.1), so the
     panel explains itself without a help page. */
  "settings.chime": ["Âm hiệu chương", "Chapter chime"],
  "settings.chime_hint": ["Chương âm dài, mục âm ngắn", "Long at chapters, short at sections"],
  "settings.chime_off": ["Tắt", "Off"],
  "settings.chime_marimba": ["Marimba", "Marimba"],
  "settings.chime_harp": ["Harp", "Harp"],
  "settings.chime_piano": ["Piano", "Piano"],
  "settings.notes": ["Chú thích", "Footnotes"],
  "settings.pronounce": ["Cách đọc riêng", "Pronunciations"],
  "settings.pronounce_hint": ["{count} từ được đọc theo cách bạn đặt", "{count} words read the way you set"],
  "settings.pronounce_none": ["Dạy giọng đọc tên riêng, từ viết tắt", "Teach the voice names and acronyms"],
  "settings.pronounce_edit": ["Sửa…", "Edit…"],
  "pronounce.title": ["Cách đọc riêng", "Pronunciations"],
  "pronounce.caption": [
    "Viết từ như trong văn bản, rồi cách nó nên được đọc. Áp dụng cho mọi lần đọc và xuất âm thanh từ lần bấm Đọc kế tiếp; chữ hiển thị và phụ đề giữ nguyên.",
    "Write the word as it appears, then how it should be said. Applies to every reading and export from the next press of Read; what is shown and the subtitles stay as written.",
  ],
  "pronounce.written": ["Từ trong văn bản", "Word as written"],
  "pronounce.spoken": ["Đọc là", "Say it as"],
  "pronounce.add": ["Thêm", "Add"],
  "pronounce.remove": ["Xoá cách đọc của {word}", "Remove the pronunciation of {word}"],
  "pronounce.empty": ["Chưa có từ nào. Ví dụ: AI → ây ai.", "No words yet. For example: GIF → jif."],
  "pronounce.failed": ["Chưa lưu được - thử lại.", "Not saved - try again."],
  "settings.notes_short": ["Rút gọn", "Short"],
  "settings.notes_short_hint": ["Chỉ đọc lời bàn, hai câu đầu", "Remarks only, two sentences"],
  "settings.notes_full": ["Đầy đủ", "Full"],
  "settings.notes_full_hint": ["Đọc nguyên văn, kể cả trích dẫn", "Read whole, citations too"],
  "settings.notes_off": ["Bỏ qua", "Off"],
  "settings.notes_off_hint": ["Không đọc chú thích, trích dẫn", "No notes, no citations"],
  /* The nudge: the text is in a language the voice in use was not made
     for. A suggestion with one button - never acted on by itself (owner,
     15/09: "gợi ý cho user là phần nội dung đang là ngôn ngữ gì và đề xuất
     nên dùng model nào"). */
  "hint.mismatch": [
    "Nội dung này là {language}, còn giọng đang chọn được làm cho thứ tiếng kia.",
    "This text is {language}; the voice in use was made for the other language.",
  ],
  "hint.no_voice": [
    "Nội dung này là {language}, nhưng chưa có giọng nào cho thứ tiếng đó.",
    "This text is {language}, but there is no voice for it yet.",
  ],
  "hint.switch": ["Đọc bằng {language}", "Read in {language}"],
  "hint.get": ["Thêm giọng {language}", "Add a {language} voice"],
  "language.vi": ["tiếng Việt", "Vietnamese"],
  "language.en": ["tiếng Anh", "English"],
  "reader.selection": ["Đọc phần đã chọn", "Read selection"],
  "player.warming": ["Đang chuẩn bị giọng đọc…", "Preparing the voice…"],
  "player.warming_voxcpm": ["Đang mở giọng VoxCPM2… Lần đầu có thể mất đến một phút.", "Opening the VoxCPM2 voice… The first time can take up to a minute."],
  /* What a screen reader hears when the reading changes state (HIG 4.2).
     Six sentences, and no more: a live region that speaks on every change
     is a live region people turn off. */
  "a11y.preparing": ["Đang chuẩn bị giọng đọc", "Preparing the voice"],
  "a11y.reading": ["Bắt đầu đọc", "Reading"],
  "a11y.paused": ["Đã tạm dừng", "Paused"],
  "a11y.resumed": ["Đọc tiếp", "Resumed"],
  "a11y.stopped": ["Đã dừng đọc", "Stopped"],
  "a11y.finished": ["Đã đọc xong", "Finished"],
  "milestone.later": [
    "Màn hình này sang bản Tauri ở mốc sau.",
    "This screen moves to the Tauri build in a later milestone.",
  ],
  /* The menu bar (HIG 4.1): every command's home, in the app's language. */
  "menu.about": ["Giới thiệu ReadEase", "About ReadEase"],
  "menu.services": ["Dịch vụ", "Services"],
  "menu.hide": ["Ẩn ReadEase", "Hide ReadEase"],
  "menu.hide_others": ["Ẩn ứng dụng khác", "Hide Others"],
  "menu.show_all": ["Hiện tất cả", "Show All"],
  "menu.quit": ["Thoát ReadEase", "Quit ReadEase"],
  "menu.file": ["Tệp", "File"],
  "menu.add_to_library": ["Thêm vào thư viện…", "Add to Library…"],
  "menu.apple_books": ["Từ Apple Books…", "From Apple Books…"],
  "menu.close_document": ["Đóng tài liệu", "Close Document"],
  "menu.edit": ["Chỉnh sửa", "Edit"],
  "menu.undo": ["Hoàn tác", "Undo"],
  "menu.redo": ["Làm lại", "Redo"],
  "menu.cut": ["Cắt", "Cut"],
  "menu.copy": ["Chép", "Copy"],
  "menu.paste": ["Dán", "Paste"],
  "menu.select_all": ["Chọn tất cả", "Select All"],
  "menu.find": ["Tìm trong tài liệu", "Find in Document"],
  "menu.view": ["Xem", "View"],
  "menu.sidebar_show": ["Mở cột bên", "Show Side Column"],
  "menu.sidebar_hide": ["Thu cột bên", "Hide Side Column"],
  "menu.text_larger": ["Cỡ chữ lớn hơn", "Make Text Bigger"],
  "menu.text_smaller": ["Cỡ chữ nhỏ hơn", "Make Text Smaller"],
  "menu.text_default": ["Cỡ chữ mặc định", "Default Text Size"],
  "menu.appearance": ["Giao diện", "Appearance"],
  "menu.fullscreen": ["Toàn màn hình", "Enter Full Screen"],
  "menu.reading": ["Đọc", "Reading"],
  "menu.play": ["Đọc tiếp", "Resume Reading"],
  "menu.pause": ["Tạm dừng", "Pause Reading"],
  "menu.stop": ["Dừng đọc", "Stop Reading"],
  "menu.read_selection": ["Đọc phần đã chọn", "Read Selection"],
  "menu.voice_settings": ["Cài đặt giọng đọc…", "Voice Settings…"],
  "menu.hub": ["Giọng đọc & mô hình…", "Voices & Models…"],
  "menu.window": ["Cửa sổ", "Window"],
  "menu.minimize": ["Thu nhỏ", "Minimize"],
  "menu.zoom": ["Phóng to", "Zoom"],
  "menu.bring_all_to_front": ["Đưa tất cả ra trước", "Bring All to Front"],
  "menu.help": ["Trợ giúp", "Help"],
  "menu.guide": ["Hướng dẫn sử dụng ReadEase", "ReadEase User Guide"],
  "menu.feedback": ["Báo lỗi hoặc góp ý…", "Report a Problem or Suggest…"],
  "menu.releases": ["Phiên bản mới nhất…", "Latest Release…"],
  "menu.logs": ["Mở thư mục nhật ký", "Show Log File"],
  /* What Control Center shows under the name while a selection is read
   * (HIG 3.19). */
  "now_playing.selection": ["Phần đã chọn", "Selected text"],
  /* In-app updates (HIG 3.20). */
  "menu.check_updates": ["Kiểm tra bản mới…", "Check for Updates…"],
  "update.download": ["Tải xuống", "Download"],
  "update.retry": ["Thử lại", "Try Again"],
  "update.continue": ["Tiếp tục sử dụng", "Continue Using ReadEase"],
  "update.short_available": ["Có bản cập nhật", "Update Available"],
  "update.short_preparing": ["Đang tải…", "Downloading…"],
  "update.short_downloading": ["Đang tải · {percent}%", "Downloading · {percent}%"],
  "update.short_ready": ["Sẵn sàng cập nhật", "Ready to Update"],
  "update.short_scheduled": ["Sẽ cài khi thoát", "Installs When Quitting"],
  "update.short_failed": ["Cập nhật chưa hoàn tất", "Update Needs Attention"],
  "update.details": ["Chi tiết cập nhật", "Update Details"],
  "update.reading_warning": ["Khởi động lại sẽ dừng lượt đọc. Tiến độ sách và Lịch sử (nếu đang bật) vẫn được giữ.", "Restarting stops the reading. Book progress and History (if on) are kept."],
  "update.title": ["Bản mới", "Software Update"],
  "update.checking": ["Đang kiểm tra…", "Checking…"],
  "update.latest": ["Bạn đang dùng bản mới nhất ({version}).", "You are on the latest version ({version})."],
  "update.available": ["Có ReadEase {version}.", "ReadEase {version} is available."],
  "update.later": ["Để sau", "Later"],
  "update.downloading_start": ["Đang tải bản {version}…", "Downloading {version}…"],
  "update.downloading": ["Đang tải bản {version}… {percent}%", "Downloading {version}… {percent}%"],
  "update.installed": ["Đã cài bản {version}. Khởi động lại để dùng.", "Version {version} is installed. Relaunch to use it."],
  "update.relaunch": ["Khởi động lại", "Relaunch"],
  "update.failed": ["Chưa cập nhật được: {error}", "Update could not complete: {error}"],
  "update.open_releases": ["Mở trang phát hành", "Open the releases page"],
  "update.released": ["Phát hành {date}", "Released {date}"],
  "update.notes": ["Ghi chú phát hành", "Release notes"],
  "update.ready": ["ReadEase {version} đã tải về, sẵn sàng cài.", "ReadEase {version} is downloaded and ready to install."],
  "update.installing": ["Đang cài bản {version}…", "Installing {version}…"],
  "update.on_quit": ["Cài đặt khi thoát", "Install When Quitting"],
  "update.on_quit_armed": ["Sẽ cài ReadEase {version} khi bạn thoát app.", "ReadEase {version} will be installed when you quit."],
  "update.install_now": ["Cài và khởi động lại", "Install and Relaunch"],
  "update.auto": ["Tự tải bản mới, cài khi thoát", "Download automatically, install when quitting"],
  "update.latest_unknown": ["Chưa kiểm tra.", "Not checked yet."],
  "menu.update_available": ["Đã có ReadEase {version} · Cập nhật…", "ReadEase {version} Is Available · Update…"],
  "menu.update_ready": ["ReadEase {version} đã sẵn sàng · Cài đặt…", "ReadEase {version} Is Ready · Install…"],
  /* Which output the voice goes to (HIG 3.21). */
  "settings.output": ["Loa", "Output"],
  "settings.output_default": ["Thiết bị ra âm mặc định của hệ", "The system's default output"],
  "settings.output_fallback": ["Không phải thiết bị mặc định của hệ - mặc định không mở được", "Not the system's default output - the default would not open"],
  "settings.output_unknown": ["Chưa biết", "Not known yet"],
} as const;

export type TextKey = keyof typeof TEXT;

// One module-level language: every screen reads it through text(), and the
// app re-renders the whole tree (key={language}) when it changes - the same
// retranslate-everything shape the Qt shell used.
// English until the Mac says otherwise (owner, 09/10: "ngôn ngữ mặc định
// của app là EN ... detect theo system"); App replaces it with
// `systemLanguage` of the Mac's own list, and a choice the person made
// outranks both.
let current: Language = "en";

/** The interface language a Mac asks for before anyone picks one:
 * Vietnamese when Vietnamese is its FIRST preferred language, English for
 * everything else - the two the app speaks. */
export function systemLanguage(preferred: readonly string[]): Language {
  return (preferred[0] ?? "").trim().toLowerCase().startsWith("vi") ? "vi" : "en";
}

export function setLanguage(language: Language): void {
  current = language;
}

export function currentLanguage(): Language {
  return current;
}

/** A number with two decimals, parted the way the reading language parts one.
 * Vietnamese writes 1,70; English writes 1.70. A control should not know
 * this, so it takes the string already written (see `Slider`). */
export function decimal(value: number, places = 2): string {
  return value.toFixed(places).replace(".", currentLanguage() === "vi" ? "," : ".");
}

export function text(key: TextKey,
                     values: Record<string, string | number> = {}): string {
  return textIn(current, key, values);
}

/** A string in a given language rather than the interface's: the words the
 * page shows as part of a DOCUMENT follow the document, as the voice does - a
 * picture's "Figure 1" under an English book (HIG 3.9). A language the table
 * does not have, or none: the interface's. */
export function textIn(language: string | null | undefined, key: TextKey,
                       values: Record<string, string | number> = {}): string {
  const chosen = language === "vi" || language === "en" ? language : current;
  let result: string = TEXT[key][chosen === "vi" ? 0 : 1];
  // A word that agrees with its number: "{count|highlight|highlights}" is the
  // first word when count is 1 and the second otherwise, and the number itself
  // stays a plain {count}. English needs it ("1 highlights", 27/09);
  // Vietnamese words do not change with a number. A count may arrive already
  // written ("11,800"), so it is compared as it would be printed.
  result = result.replace(/\{(\w+)\|([^|}]*)\|([^}]*)\}/g,
    (_, name: string, one: string, many: string) => (String(values[name]) === "1" ? one : many));
  for (const [name, value] of Object.entries(values)) {
    result = result.replace(`{${name}}`, String(value));
  }
  return result;
}


/* ---------------------------------------------------------------------------
 * What the ENGINE says, in the reader's language.
 *
 * The table above is the shell's own wording. This one is not: these are the
 * sentences the Python engine writes - an EPUB that will not parse, a PDF with
 * no text layer, a library written by a newer build - and the engine writes
 * every one of them in Vietnamese, whatever language the interface is set to.
 * They were ported verbatim from the Qt shell's ui/i18n.py, the same way the
 * static table above was, and for the same reason: the shell that ships is the
 * one that has to say them.
 *
 * They reach the screen through a transport wrapper. `engine.rs` formats a
 * refusal as `engine refused <method>: <what the engine said>`, and nothing on
 * this side ever took that apart - so a reader met
 * `engine refused library.import: PDF không có lớp văn bản; …`, with the
 * plumbing showing, in Vietnamese, in an English interface. Stripping the
 * wrapper is not cosmetic here: an exact-match lookup can never fire while the
 * sentence is still wearing it.
 *
 * Lookup order mirrors the Python `Localizer.runtime`: exact table first, then
 * the patterns, then the message unchanged. An unrecognised sentence keeps its
 * own words - a message nobody wrote a translation for is still a true message,
 * and must not be swallowed.
 * ------------------------------------------------------------------------ */

const RUNTIME_EN: Record<string, string> = {
  "không": "zero",
  "một": "one",
  "bốn": "four",
  "năm": "five",
  "sáu": "six",
  "bảy": "seven",
  "tám": "eight",
  "chín": "nine",
  "mười": "ten",
  " mươi": "-ty",
  "mốt": "one",
  "tư": "four",
  "lăm": "five",
  "thứ ": "number ",
  "thứ nhất": "first",
  "thứ tư": "fourth",
  "ReadEase chưa được phép đọc thư mục Apple Books.": "ReadEase has not been allowed to read the Apple Books folder.",
  "Mở tài liệu hoặc dán nội dung để bắt đầu.": "Open a document or paste text to begin.",
  "Không thể mở tài liệu.": "Could not open the document.",
  "Tài liệu đã được thêm nhưng chưa thể tải lại. Hãy mở lại ứng dụng.": "The document was added but could not be reloaded. Reopen the app.",
  "Đã thêm tài liệu nhưng chưa thể tải lại.": "Document added but not reloaded.",
  "Không thể tải thư viện cục bộ. Hãy mở lại ứng dụng.": "Could not load the local library. Reopen the app.",
  "Không thể tải thư viện cục bộ.": "Could not load the local library.",
  "Tài liệu đã có trong thư viện; đã mở lại.": "This document is already in the library and has been reopened.",
  "Đã thêm tài liệu vào thư viện.": "Document added to the library.",
  "Không thể tải tài liệu từ thư viện cục bộ. Hãy mở lại ứng dụng.": "Could not load the document from the local library. Reopen the app.",
  "Không tìm thấy tài liệu trong thư viện.": "The document was not found in the library.",
  "Tài liệu không có đoạn văn có thể đọc.": "This document has no readable paragraphs.",
  "Sẵn sàng đọc.": "Ready to read.",
  "Không thể lưu vị trí đọc. Tài liệu vẫn có thể mở lại.": "Could not save the reading position. The document can still be reopened.",
  "Không thể lưu vị trí đọc.": "Could not save the reading position.",
  "Không thể lưu tùy chọn đọc. Tài liệu vẫn có thể mở lại.": "Could not save reading preferences. The document can still be reopened.",
  "Không thể lưu tùy chọn đọc.": "Could not save reading preferences.",
  "Hãy mở một tài liệu trước khi bấm đọc.": "Open a document before pressing Read.",
  "Hãy chọn một phần nội dung để đọc.": "Select some text to read.",
  "Nội dung dán vượt quá giới hạn 100.000 ký tự.": "Pasted text exceeds the 100,000-character limit.",
  "Hãy dán nội dung trước khi bấm đọc.": "Paste some text before pressing Read.",
  "Phần đã chọn vượt quá giới hạn 100.000 ký tự.": "The selection exceeds the 100,000-character limit.",
  "Không thể đọc phần đã chọn.": "Could not read the selection.",
  "Không tìm thấy nội dung đang chọn.": "No selected text was found.",
  "ReadEase cần quyền Trợ năng để gửi lệnh sao chép tới ứng dụng bạn đang dùng. Hãy bật ReadEase trong Cài đặt hệ thống > Quyền riêng tư & Bảo mật > Trợ năng rồi thử lại.": "ReadEase needs Accessibility permission to send the copy command to the app you are using. Enable ReadEase in System Settings > Privacy & Security > Accessibility, then try again.",
  "Không tìm thấy nội dung đang chọn. Hãy bôi đen phần muốn nghe rồi nhấn phím tắt đọc.": "No selected text was found. Select the text you want to hear, then press the read shortcut.",
  "Không quét đọc được từ cửa sổ này. Hãy chuyển sang ứng dụng có phần chữ bạn muốn nghe rồi thử lại.": "A selection cannot be read from this window. Switch to the app holding the text you want to hear, then try again.",
  "Phần đang chọn được đánh dấu là nội dung bí mật nên ReadEase không đọc.": "The selection is marked as concealed content, so ReadEase does not read it.",
  "Không đăng ký được phím tắt này; macOS hoặc ứng dụng khác đang dùng nó. Hãy chọn tổ hợp khác.": "This shortcut could not be registered; macOS or another app is already using it. Choose a different combination.",
  "ReadEase không thể xác nhận đã khôi phục clipboard nên đã dừng trước khi đọc.": "ReadEase could not confirm that the clipboard was restored, so it stopped before reading.",
  "Phím tắt quét đọc chưa sẵn sàng. Hãy mở lại ReadEase.": "The read-selection shortcut is not ready. Reopen ReadEase.",
  "Phần nội dung đã chọn vượt quá 100.000 ký tự.": "The selected text exceeds 100,000 characters.",
  "Đang chuẩn bị giọng đọc…": "Preparing voice data…",
  "Đang đọc": "Reading",
  "Đã tạm dừng": "Paused",
  "Không thể tiếp tục đọc.": "Could not continue reading.",
  "Đang kiểm tra giọng đọc…": "Checking the voice…",
  "Đang tải mô hình…": "Downloading the model…",
  "Đang kiểm tra…": "Checking…",
  "Sẵn sàng.": "Ready.",
  "Mô hình đọc tiếng Việt đã sẵn sàng.": "The Vietnamese voice model is ready.",
  "Đang tải mô hình đọc tiếng Việt lần đầu…": "Downloading the Vietnamese voice model for the first time…",
  "Đang tải bộ giải mã âm thanh…": "Downloading the audio decoder…",
  "Đang kiểm tra bộ đọc tiếng Việt…": "Checking the Vietnamese voice engine…",
  "Không thể chuẩn bị mô hình đọc tiếng Việt. Hãy kiểm tra mạng và thử lại.": "Could not prepare the Vietnamese voice model. Check your connection and try again.",
  // The English model's download, in the same voice as the Vietnamese one's.
  "Đang tải giọng đọc tiếng Anh (khoảng 330 MB)…": "Downloading the English voice (about 330 MB)…",
  "Đang kiểm tra giọng đọc tiếng Anh…": "Checking the English voice…",
  "Giọng đọc tiếng Anh đã sẵn sàng.": "The English voice is ready.",
  "Bộ dịch đã sẵn sàng.": "The translator is ready.",
  "Đang tải bộ dịch (khoảng 1,1 GB)…": "Downloading the translator (about 1.1 GB)…",
  "Chưa tải được bộ dịch. Kiểm tra kết nối mạng và dung lượng trống, rồi thử lại.": "Could not download the translator. Check your connection and free space, then try again.",
  "Tệp bộ dịch tải về không khớp bản đã kiểm định. Hãy thử tải lại.": "The downloaded translator does not match the verified file. Try downloading again.",
  // The VoxCPM2 voice's download, in the same voice as the translator's.
  "Giọng VoxCPM2 đã sẵn sàng.": "The VoxCPM2 voice is ready.",
  // The engine says this phase without a size (`voxcpm/model.py`, which a test
  // keeps translated): the row's size comes from the status.
  "Đang tải giọng VoxCPM2…": "Downloading the VoxCPM2 voices…",
  "Chưa tải được giọng VoxCPM2. Kiểm tra kết nối mạng và dung lượng trống, rồi thử lại.": "Could not download the VoxCPM2 voice. Check your connection and free space, then try again.",
  "Tệp giọng VoxCPM2 tải về không khớp bản đã kiểm định. Hãy thử tải lại.": "The downloaded VoxCPM2 voice does not match the verified file. Try downloading again.",
  "Máy này chưa có bộ chạy giọng VoxCPM2, nên chưa tải giọng được.": "This Mac does not have the VoxCPM2 runtime yet, so the voice cannot be downloaded.",
  "Giọng VoxCPM2 vừa dừng giữa chừng. Hãy đọc lại câu này.": "The VoxCPM2 voice stopped partway. Read this sentence again.",
  "Giọng VoxCPM2 không đọc được câu này.": "The VoxCPM2 voice could not read this sentence.",
  "Giọng VoxCPM2 chưa có trên máy này.": "The VoxCPM2 voice is not on this Mac yet.",
  "Không khởi động được giọng VoxCPM2.": "The VoxCPM2 voice could not start.",
  "Giọng VoxCPM2 không trả lời.": "The VoxCPM2 voice is not responding.",
  "Giọng VoxCPM2 đã dừng.": "The VoxCPM2 voice stopped.",
  "Giọng VoxCPM2 trả lời sai.": "The VoxCPM2 voice gave a reply it should not have.",
  "Giọng đọc tiếng Anh chưa được tải về máy.": "The English voice has not been downloaded to this Mac.",
  "Không thể tải giọng đọc tiếng Anh. Hãy kiểm tra mạng và thử lại.": "Could not download the English voice. Check your connection and try again.",
  "Máy đã hết dung lượng trống nên chưa tải xong giọng đọc tiếng Anh. Hãy giải phóng bớt dung lượng rồi thử lại.": "This Mac ran out of free space before the English voice finished downloading. Free some space and try again.",
  "Không tìm thấy dữ liệu Apple Books trên máy này.": "No Apple Books data was found on this Mac.",
  "Không đọc được dữ liệu Apple Books. Hãy thử lại sau.": "Could not read the Apple Books data. Try again in a moment.",
  "Chưa có bản sao lưu, nên không thể hoàn tác nếu sai.": "No backup was taken, so a mistake could not be undone.",
  "Apple Books đang mở. Hãy thoát Apple Books rồi thử lại.": "Apple Books is open. Quit Apple Books, then try again.",
  "Không thể chuẩn bị giọng đọc. Hãy kiểm tra kết nối mạng và Thử lại.": "Could not prepare the voice. Check your connection and try again.",
  "Vui lòng chọn sách hoặc tài liệu: EPUB, PDF, Word, RTF, ODT, Markdown, HTML hoặc TXT.": "Choose a book or document: EPUB, PDF, Word, RTF, ODT, Markdown, HTML or TXT.",
  "Không thể đọc tệp đã chọn.": "Could not read the chosen file.",
  "Tài liệu văn bản vượt giới hạn 20 MB.": "The text document is over the 20 MB limit.",
  "Tệp UTF-16 bị hỏng.": "The UTF-16 file is damaged.",
  "Chưa đọc được bảng mã của tệp này. Hãy lưu lại tệp ở dạng UTF-8 rồi nhập lại.": "This file's text encoding cannot be read. Save it as UTF-8 and import it again.",
  "Tài liệu có quá nhiều chương.": "The document has too many chapters.",
  "Tài liệu quá dài để nhập.": "The document is too long to import.",
  "Tài liệu không có chữ để đọc.": "The document has no text to read.",
  "Tệp HTML bị hỏng.": "The HTML file is damaged.",
  "Tệp Word (.docx) bị hỏng hoặc không đúng định dạng.": "The Word file (.docx) is damaged or not in the right format.",
  "Tệp Word vượt giới hạn an toàn.": "The Word file is over the safety limit.",
  "Tệp Word (.docx) bị hỏng.": "The Word file (.docx) is damaged.",
  "Máy này thiếu công cụ chuyển đổi văn bản của macOS.": "This Mac is missing the macOS text conversion tool.",
  "Chuyển đổi tài liệu mất quá lâu.": "Converting the document took too long.",
  "Không chuyển đổi được tài liệu.": "Could not convert the document.",
  "Tài liệu bị hỏng hoặc không đúng định dạng.": "The document is damaged or not in the right format.",
  "Tài liệu vượt giới hạn an toàn.": "The document is over the safety limit.",
  "Không tìm thấy tệp đã chọn.": "The selected file was not found.",
  "Không thể kiểm tra tệp đã chọn.": "Could not inspect the selected file.",
  "Tệp vượt giới hạn dung lượng 200 MiB.": "The file exceeds the 200 MiB size limit.",
  "Không thể chuẩn bị thư viện để sao chép tài liệu.": "Could not prepare the library to copy the document.",
  "Không thể cập nhật thư viện cục bộ; tài liệu chưa được thêm.": "Could not update the local library; the document was not added.",
  "Không thể sao chép tài liệu vào thư viện cục bộ.": "Could not copy the document into the local library.",
  "PDF có tiêu đề quá dài.": "The PDF title is too long.",
  "PDF chứa quá nhiều khối văn bản.": "The PDF contains too many text blocks.",
  "PDF có nội dung đọc quá dài.": "The PDF contains too much readable text.",
  "PDF được bảo vệ bằng mật khẩu nên không thể đọc.": "Password-protected PDFs are not supported.",
  "Không thể đọc tệp PDF bị hỏng.": "The damaged PDF could not be read.",
  "PDF có số trang không hợp lệ hoặc vượt giới hạn.": "The PDF page count is invalid or exceeds the limit.",
  "PDF không có lớp văn bản; bản MVP chưa hỗ trợ OCR.": "This PDF has no text layer; OCR is not supported yet.",
  "EPUB được mã hóa nên không thể đọc.": "Encrypted EPUB files are not supported.",
  "EPUB không có nội dung đọc trong spine.": "The EPUB spine contains no readable content.",
  "Không thể đọc tệp EPUB bị hỏng.": "The damaged EPUB could not be read.",
  "Không thể đọc hình ảnh trong EPUB.": "An EPUB image could not be read.",
  "Sẵn sàng tải giọng đọc.": "Ready to download voice data.",
  "Đang dừng sau bước tải hiện tại…": "Stopping after the current download step…",
  "Đã hủy chuẩn bị giọng đọc.": "Voice setup was cancelled.",
  "EPUB chứa đường dẫn không an toàn.": "The EPUB contains an unsafe path.",
  "EPUB chứa quá nhiều thành phần.": "The EPUB contains too many entries.",
  "EPUB không có mục lục ZIP hợp lệ.": "The EPUB has no valid ZIP directory.",
  "EPUB có mục lục ZIP không nhất quán.": "The EPUB ZIP directory is inconsistent.",
  "EPUB nhiều phần không được hỗ trợ.": "Multi-part EPUB archives are not supported.",
  "EPUB ZIP64 không được hỗ trợ trong bản MVP.": "ZIP64 EPUB files are not supported yet.",
  "Mục lục EPUB vượt giới hạn an toàn.": "The EPUB directory exceeds the safety limit.",
  "Mục lục EPUB không hợp lệ.": "The EPUB directory is invalid.",
  "Mục lục EPUB khai báo số thành phần không nhất quán.": "The EPUB directory declares an inconsistent entry count.",
  "Một thành phần EPUB vượt giới hạn an toàn.": "An EPUB entry exceeds the safety limit.",
  "EPUB chứa đường dẫn nội dung không an toàn.": "The EPUB contains an unsafe content path.",
  "EPUB có tiêu đề quá dài.": "The EPUB title is too long.",
  "EPUB chứa mục tệp trùng lặp.": "The EPUB contains duplicate file entries.",
  "EPUB vượt giới hạn dung lượng an toàn.": "The EPUB exceeds the safe size limit.",
  "Một thành phần EPUB bị hỏng.": "An EPUB entry is damaged.",
  "EPUB chứa đường dẫn nội dung không hợp lệ.": "The EPUB contains an invalid content path.",
  "EPUB thiếu đường dẫn package.": "The EPUB package path is missing.",
  "EPUB manifest chứa quá nhiều mục.": "The EPUB manifest contains too many items.",
  "EPUB spine chứa quá nhiều mục đọc.": "The EPUB spine contains too many reading items.",
  "EPUB tạo ra quá nhiều chương.": "The EPUB produces too many chapters.",
  "EPUB tạo ra quá nhiều đoạn đọc.": "The EPUB produces too many readable paragraphs.",
  "EPUB có nội dung đọc quá dài.": "The EPUB contains too much readable text.",
  "EPUB chứa đường dẫn hình ảnh từ xa.": "The EPUB contains a remote image path.",
  "Nội dung hình ảnh EPUB không còn khớp với bản đã nhập.": "The EPUB image content no longer matches the imported copy.",
  "Chương EPUB chứa quá nhiều hình ảnh.": "The EPUB chapter contains too many images.",
  "EPUB chứa đường dẫn hình ảnh không hợp lệ.": "The EPUB contains an invalid image path.",
  "EPUB tạo ra quá nhiều hình ảnh đọc.": "The EPUB produces too many readable images.",
  "EPUB có quá nhiều chú thích.": "The EPUB contains too many footnotes.",
  "Nguồn EPUB được quản lý không còn an toàn.": "The managed EPUB source is no longer safe.",
  "Spine EPUB không còn khớp bản đã nhập.": "The EPUB spine no longer matches the imported copy.",
  "Nguồn EPUB được quản lý đã thay đổi.": "The managed EPUB source has changed.",
  "Nguồn EPUB không khớp bản đã nhập.": "The EPUB source does not match the imported copy.",
  "Không thể dọn dẹp bản sao nhập tạm trong thư viện.": "Could not clean up the temporary imported copy in the library.",
  "Thư viện có bản sao chưa hoàn tất; cần sửa thư viện trước khi nhập lại.": "The library contains an incomplete copy; repair the library before importing again.",
  "Không thể dọn dẹp bản sao nhập tạm; lần nhập sau sẽ thử lại.": "Could not clean up the temporary imported copy; the next import will try again.",
  "Không thể khóa thư viện cục bộ để nhập tài liệu.": "Could not lock the local library for import.",
  "Không thể đóng tệp khóa import sau lỗi chính.": "Could not close the import lock file after the primary error.",
  "Không thể truy cập dữ liệu thư viện cục bộ.": "Could not access the local library data.",
  "Không thể mở dữ liệu thư viện cục bộ.": "Could not open the local library data.",
  "Dữ liệu tài liệu trong thư viện cục bộ bị hỏng.": "The document data in the local library is damaged.",
  "Không thể lưu tài liệu đang mở.": "Could not save which document is open.",
  "Dữ liệu tài liệu đang mở trong thư viện cục bộ bị hỏng.": "The record of the open document in the local library is damaged.",
  "Dữ liệu tiến độ đọc trong thư viện cục bộ bị hỏng.": "The reading-progress data in the local library is damaged.",
  "Không thể tạo giọng đọc cho đoạn này.": "Could not create the voice for this paragraph.",
  "Mô hình đọc tiếng Việt chưa được chuẩn bị.": "The Vietnamese voice model has not been prepared yet.",
  "Máy đã hết dung lượng trống nên chưa tải xong giọng đọc. Hãy giải phóng bớt dung lượng rồi thử lại.": "This Mac ran out of free space before the voice finished downloading. Free up some space, then try again.",
  // Authored by the SHELL side (`engine.rs`, `ENGINE_GONE`) rather than
  // the engine: when the engine process disappears there is nobody left
  // to say anything. Kept in this table so the sentence reaches an
  // English reader the same way every engine sentence does.
  "Bộ máy đọc đã dừng đột ngột. Hãy khởi động lại ứng dụng.": "The reading engine stopped unexpectedly. Please restart the app.",
};

/** Sentences carrying a number or a title, so they cannot be looked up whole.
 *
 * Ported from Python `re` to JS `RegExp`: the sources are identical, the
 * replacements changed `\1` to `$1`. Written with `new RegExp` rather than a
 * literal because four of them contain `/`. Matching emulates Python's
 * `fullmatch` (the whole string, not a part of it) by checking the match
 * covers everything - anchors are already in the sources, and this holds even
 * if one day one is not. */
const RUNTIME_PATTERNS: ReadonlyArray<readonly [RegExp, string]> = [
  [new RegExp("^Chương (\\d+)/(\\d+) · Đoạn (\\d+)/(\\d+)$"), "Chapter $1/$2 · Paragraph $3/$4"],
  [new RegExp("^Đang chuẩn bị đoạn (\\d+)/(\\d+)…$"), "Preparing part $1/$2…"],
  [new RegExp("^Đang đọc đoạn (\\d+)/(\\d+)$"), "Reading part $1/$2"],
  [new RegExp("^Đã tạm dừng · Đoạn (\\d+)/(\\d+)$"), "Paused · Part $1/$2"],
  [new RegExp("^(.+) có XML quá phức tạp\\.$"), "$1 contains XML that is too complex."],
  [new RegExp("^(.+) chứa khai báo XML không an toàn\\.$"), "$1 contains unsafe XML declarations."],
  [new RegExp("^(.+) không phải XML hợp lệ\\.$"), "$1 is not valid XML."],
  [new RegExp("^EPUB thiếu thành phần bắt buộc: (.+)\\.$"), "The EPUB is missing a required component: $1."],
  [new RegExp("^Thư viện này được tạo bởi bản ReadEase mới hơn \\(dữ liệu v(\\d+), bản này đọc tới v(\\d+)\\)\\. Hãy cài lại bản mới nhất\\.$"), "This library was written by a newer ReadEase (data v$1, this build reads up to v$2). Please install the latest version."],
  [new RegExp("^Không có bước nâng cấp dữ liệu lên v(\\d+)\\.$"), "No upgrade step to data v$1."],
  [new RegExp("^Nâng cấp dữ liệu từ v(\\d+) lên v(\\d+) không xong; thư viện được giữ nguyên như cũ\\.$"), "Upgrading data from v$1 to v$2 did not finish; the library was left exactly as it was."],
  [new RegExp("^Tệp (.+) tải về không khớp bản đã kiểm định, nên chưa dùng được\\. Hãy thử tải lại\\.$"), "The downloaded file $1 does not match the verified copy, so it cannot be used. Try the download again."],
  [new RegExp("^(.+) - Nam Bộ$"), "$1 - Southern Vietnamese"],
  [new RegExp("^(.+) - Bắc Bộ$"), "$1 - Northern Vietnamese"],
];

/** The transport wrapper `engine.rs` puts around a refusal.
 *
 * Method names carry dots (`library.import`), hence `[\w.]`. Only the refusal
 * shape is stripped: `engine timeout on …`, `spawn engine: …` and `bad
 * payload: …` are this side's own words, already English, and are left alone
 * so a transport failure never gets dressed up as an engine sentence. */
const ENGINE_REFUSAL = /^engine refused [\w.]+: /;

/** The engine's own lead-in to a failure it reports: `model.prepare failed: `.
 * Dotted lowercase method names only, so a sentence that happens to contain
 * "failed:" is never cut. */
const ENGINE_FAILED = /^[a-z_]+(\.[a-z_]+)+ failed: /;

/** One engine sentence, said in the language the interface is set to. */
export function runtime(message: string): string {
  message = message.replace(ENGINE_FAILED, "");
  if (currentLanguage() === "vi") return message;
  const exact = RUNTIME_EN[message];
  if (exact !== undefined) return exact;
  for (const [pattern, replacement] of RUNTIME_PATTERNS) {
    const found = pattern.exec(message);
    if (found && found[0] === message) return message.replace(pattern, replacement);
  }
  return message;
}

/** What to put in front of a person when an engine call was rejected.
 *
 * Takes the rejection whatever shape it arrived in, drops the transport
 * wrapper, and says the rest in their language. Both halves matter to both
 * languages: a Vietnamese reader stops seeing `engine refused library.import:`
 * in front of a sentence written for them, and an English one stops seeing the
 * sentence in Vietnamese. */
export function engineMessage(error: unknown): string {
  if (String(error).includes("export_busy")) return text("audiobook.busy");
  return runtime(String(error).replace(ENGINE_REFUSAL, ""));
}
