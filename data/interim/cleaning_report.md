# ViHealthQA – Cleaning report

- Generated: 2026-12-18T14:01:22+00:00
- Raw dataset revision: `d90a62deedfc822a15de3f35535bb41474e4d3f4`

## Raw files

| Split | File | Rows | Expected | SHA-256 |
|---|---|---|---|---|
| train | train.csv | 7009 | 7009 | `84da24ef324fcf5f…` |
| dev | val.csv | 993 | 993 | `e120a4e949909d39…` |
| test | test.csv | 2013 | 2013 | `6b415860d968e100…` |

## Raw text issues fixed by normalization (NFC, invisible chars, whitespace)

| Field | Not NFC | Invisible chars | NBSP / special spaces | Changed by normalization |
|---|---|---|---|---|
| question | 5 | 6 | 12 | 29 |
| answer | 28 | 3 | 0 | 63 |

## Repair rules

| Rule | Question occ. (rows) | Answer occ. (rows) |
|---|---|---|
| html_unescape | 0 (0) | 5 (3) |
| char_map | 5 (4) | 10 (8) |
| orphan_combining_mark | 1 (1) | 0 (0) |
| glued_sentence_split | 242 (188) | 4559 (1731) |
| glued_sentence_skipped_exception | 17 (15) | 4 (3) |

Character map breakdown: `Ð -> Đ`: 2, `ß -> β`: 4, `ƣ -> ư`: 1, `⁄ -> /`: 8

Glued-sentence exceptions left untouched: `PGS.TS` ×5, `TP.HCM` ×4, `H.Pylori` ×2, `V.A` ×2, `F.O.T` ×2, `I.V` ×1, `I.M` ×1, `Tp.HCM` ×1, `M.Orcvax` ×1, `TP.Cao` ×1, `E.Coli` ×1

## Effect

| Field | Rows changed (beyond strip) | Unique raw | Unique cleaned | Empty after cleaning |
|---|---|---|---|---|
| question | 221 | 9990 | 9990 | 0 |
| answer | 1785 | 9895 | 9893 | 0 |

## Examples (first occurrences per rule)

### glued_sentence_split

| Sample | Field | Match | Replacement | Context (before change) |
|---|---|---|---|---|
| train:12 | question | `.N` | `. N` | …ải lượng dưới ngưỡng phát hiện.Nhiều báo chính thống cũng lưu… |
| train:13 | question | `.S` | `. S` | …ua được. Đó là cách đây 10 năm.Sau khi sinh, em ăn canh cua đ… |
| train:55 | question | `.C` | `. C` | … trà gừng hòa tan, vải thiều...Cơ thể em hơi gầy, hay bị đau … |
| train:190 | question | `.X` | `. X` | … bảo tôi phải tiêm ở bệnh viện.Xin bác sĩ cho biết khi nào tô… |
| train:208 | question | `.T` | `. T` | …viện về nhà nuôi lớn khỏe mạnh.Tôi được bệnh viện chữa trị, b… |
| train:208 | question | `.T` | `. T` | …liệu mỗi ngày mới đi khỏe được.Tôi ly dị năm 2013 đến giờ và … |
| train:208 | question | `.X` | `. X` | …ăng thì chân tay trái khỏe hơn.Xin bác sĩ tư vấn cho tôi có n… |
| train:223 | question | `.C` | `. C` | …ẫn tỉnh táo, có khi lơ mơ chút.Các điều dưỡng đã sơ cấp cứu b… |
| train:223 | question | `.X` | `. X` | …n cho tôi xuất viện trong ngày.Xin hỏi với biểu hiện sau tiêm… |
| train:287 | question | `.H` | `. H` | …ụt do tác động của virus cúm B.Hiện nay em có đăng ký tiêm va… |
| train:338 | question | `.B` | `. B` | … phải); chỉ số AMH chỉ có 0.68.Bác sĩ có chẩn đoán em phải th… |
| train:350 | question | `.V` | `. V` | …tôi thấy mình khỏe bình thường.Vậy tôi có thể tiêm vaccine Co… |

### glued_sentence_skipped_exception

| Sample | Field | Match | Replacement | Context (before change) |
|---|---|---|---|---|
| train:102 | question | `H.Pylori` | `` | …Nhiễm vi khuẩn H.Pylori nên ăn và kiêng gì và c… |
| train:1071 | question | `PGS.TS` | `` | …m vaccine ở đâu không? Nhờ PGS.TS Trần Đắc Phu giải đáp giúp … |
| train:1142 | question | `I.V` | `` | …hông? Những thuốc có ký hiệu I.V hoặc I.M tiêm nội nhãn được … |
| train:1142 | question | `I.M` | `` | …ng thuốc có ký hiệu I.V hoặc I.M tiêm nội nhãn được không?… |
| train:1158 | question | `H.Pylori` | `` | …ó tác dụng điều trị vi khuẩn H.Pylori không?… |
| train:1255 | question | `TP.HCM` | `` | …Xin cho biết, tại TP.HCM khi nào có vaccine dịch vụ… |
| train:1463 | question | `V.A` | `` | …Sau cắt amidan và nạo V.A bị ngứa họng, ho có đờm liệu… |
| train:1550 | question | `Tp.HCM` | `` | …iều trị ở bênh viện chợ rẫy Tp.HCM, 20 ngày thì được về nhà. … |
| train:1734 | question | `TP.HCM` | `` | … muốn đến bệnh viện Tâm Anh TP.HCM để khám thì quy trình như … |
| train:1739 | question | `M.Orcvax` | `` | …ip 0,5 ml và uống vaccine tả M.Orcvax tại VNVC. Bây giờ, tôi … |
| train:4863 | question | `PGS.TS` | `` | …người buôn bán nhỏ lẻ thưa PGS.TS Trần Đắc Phu?… |
| train:5481 | question | `PGS.TS` | `` | …Câu hỏi cho PGS.TS Trần Đắc Phu. Tôi có tiền s… |

### char_map

| Sample | Field | Match | Replacement | Context (before change) |
|---|---|---|---|---|
| train:441 | question | `⁄` | `/` | …Gãy 1⁄3 xương quay trái kiểu hở hàm … |
| train:505 | question | `ß` | `β` | …ghiệm Creatinin và xét nghiệm ß-2 microglobulin thế nào là bấ… |
| train:5317 | question | `⁄` | `/` | …Đoạn 1⁄3 dưới giãn 3.2 mm và đoạn 1⁄3… |
| train:5317 | question | `⁄` | `/` | …1⁄3 dưới giãn 3.2 mm và đoạn 1⁄3 trên giãn 4.3 mm có phải là … |
| dev:845 | question | `⁄` | `/` | …Răng khôn mọc được 1⁄3 nhưng chưa nhổ có sao không?… |
| train:505 | answer | `ß` | `β` | …cân nặng (kg)2. Về xét nghiệm ß-2 microglobulin: Trước tiên m… |
| train:505 | answer | `ß` | `β` | …khảo 1 số thông tin dưới đây: ß-2 microglobulin là một protei… |
| train:505 | answer | `ß` | `β` | … Những thay đổi trong nồng độ ß-2 microglobulin trong huyết t… |
| train:2026 | answer | `Ð` | `Đ` | …c lựa chọn phẫu thuật bao gồm:Ðốt lạnh bằng nitơ lỏng - Đốt đ… |
| train:3072 | answer | `⁄` | `/` | …Cháu bị đau một mắt phải hay 1⁄2 mắt phải?Triệu chứng đau mắt… |
| train:3690 | answer | `ƣ` | `ư` | …trí biểu hiện (dị ứng thông thƣờng biểu hiện ngoài da và niêm… |
| train:5989 | answer | `Ð` | `Đ` | … lựa chọn phẫu thuật bao gồm: Ðốt lạnh bằng nitơ lỏng - Đốt đ… |

### orphan_combining_mark

| Sample | Field | Match | Replacement | Context (before change) |
|---|---|---|---|---|
| test:84 | question | `U+0323` | `` | …nh INR:2,8 - 3, huyết áp thấp.̣ Ngoài ra tôi còn bị bênh viêm… |

### html_unescape

| Sample | Field | Match | Replacement | Context (before change) |
|---|---|---|---|---|
| train:325 | answer | `&gt;` | `>` | …bình thường khi: Pepsinogen I &gt; 70 ng/mL, Pepsinogen II &gt; … |
| train:325 | answer | `&gt;` | `>` | … &gt; 70 ng/mL, Pepsinogen II &gt; 7,5 ng/mL và Tỷ lệ PG I/ II &… |
| train:325 | answer | `&gt;` | `>` | …; 7,5 ng/mL và Tỷ lệ PG I/ II &gt; 3 ng/mL. Trong trường hợp kết… |
| test:1809 | answer | `&lt` | `<` | … 3 tháng, nếu độ lọc cầu thận &lt=60ml/phút/m2 da kéo dài trong… |
| test:1922 | answer | `&gt` | `>` | …n giản không đau độ chính xác &gt: 90%.… |

All individual changes are listed in `cleaning_events.jsonl`.
