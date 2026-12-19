# ViHealthQA – Personal information (PII) scan

- Generated: 2026-12-18T14:01:30+00:00
- Input: `data\interim\samples_clean.jsonl` (sha256 `5c94c8e251aded28…`), 10015 samples
- Method: regex heuristics (see `src/preprocessing/pii.py`). Precision and recall were not measured; absence of a finding does not prove absence of PII.
- **Detection only: no text was modified.** All examples below are masked.

## Findings by type

| Type | Question occ. (rows) | Answer occ. (rows) | Categories |
|---|---|---|---|
| phone_number | 0 (0) | 13 (12) | organization_contact: 13 |
| email | 0 (0) | 0 (0) | – |
| url | 0 (0) | 0 (0) | – |
| id_number | 0 (0) | 0 (0) | – |
| insurance_card | 0 (0) | 0 (0) | – |
| name_with_title | 15 (14) | 5 (5) | professional_name: 20 |
| self_introduced_name | 2 (2) | 0 (0) | personal_identifier: 2 |
| full_name_pattern | 0 (0) | 1 (1) | personal_identifier: 1 |
| date_of_birth | 0 (0) | 0 (0) | – |
| birth_year | 28 (22) | 6 (6) | quasi_identifier: 34 |
| street_address | 0 (0) | 0 (0) | – |
| age_mention | 984 (838) | 571 (427) | quasi_identifier: 1555 |

Not found: `email`, `url`, `id_number`, `insurance_card`, `date_of_birth`, `street_address`

## Findings by category

| Category | Occurrences | Samples | Samples by split |
|---|---|---|---|
| personal_identifier | 3 | 3 | train: 2, test: 1 |
| quasi_identifier | 1589 | 1097 | train: 780, test: 213, dev: 104 |
| professional_name | 20 | 18 | train: 12, test: 5, dev: 1 |
| organization_contact | 13 | 12 | train: 7, dev: 3, test: 2 |

- `personal_identifier`: possible identifiers of askers/patients (names, personal numbers, contacts).
- `quasi_identifier`: birth year, date of birth, age, address fragments – identifying only in combination.
- `professional_name`: named healthcare professionals (public professional role).
- `organization_contact`: hotline numbers of hospitals / organizations.

Samples with a `personal_identifier` finding: test:942, train:4979, train:5755.

## Masked examples

### name_with_title

| Sample | Field | Category | Masked context |
|---|---|---|---|
| train:115 | question | professional_name | …bình thường. Vậy em muốn đăng ký bác sĩ L. H. mổ thì làm thế nào? Nếu mổ thành công t… |
| train:970 | question | professional_name | …ợp tử ở chỉ số PAL-1/serpine 1). Bác sĩ L. H. cho em hỏi có phải nguyên nhân này khiế… |
| train:1071 | question | professional_name | …ký tiêm vaccine ở đâu không? Nhờ PGS.TS T. Đ. P. giải đáp giúp tôi.… |
| train:1294 | answer | professional_name | …ở đấy sẽ hỗ trợ bạn để được gặp ThS. BS Đ. T. H. L. sớm nhất có thể ở bất cứ khi nào. Có th… |
| train:2053 | question | professional_name | …Bác sĩ B. T. C. đã gặp trường hợp nào thuộc nhóm đối tư… |
| train:2140 | question | professional_name | …Cháu muốn đặt câu hỏi cho bác sĩ L. H.. Cháu kết hôn đã được 10 năm, hành trìn… |
| train:3442 | question | professional_name | …u được biết bệnh viện Tâm Anh có bác sĩ L. H. đã từng giúp nhiều ca có chỉ số AMH thấ… |
| train:4619 | question | professional_name | …bệnh tại TP HCM như thế nào thưa bác sĩ T. H. K.? Chúng ta có thể nghĩ rằng đã đạt đỉnh … |
| train:4863 | question | professional_name | …ng và người buôn bán nhỏ lẻ thưa PGS.TS T. Đ. P.?… |
| train:5481 | question | professional_name | …Câu hỏi cho PGS.TS T. Đ. P.. Tôi có tiền sử bị dị ứng thuốc kháng s… |

### birth_year

| Sample | Field | Category | Masked context |
|---|---|---|---|
| train:344 | answer | quasi_identifier | …Bạn sinh năm 200x, năm nay bạn 17 tuổi. Răng của bạn có c… |
| train:517 | question | quasi_identifier | …ne Covid-19 cho 4 người trong gia đình, sinh năm 200x, 200x, 197x, 198x.… |
| train:733 | question | quasi_identifier | …ợc hơn 10 năm, đã có hai bé gái. Một bé sinh 201x và một bé sinh 201x. Hiện mình đang có … |
| train:733 | question | quasi_identifier | … hai bé gái. Một bé sinh 201x và một bé sinh 201x. Hiện mình đang có kế hoạch sinh thêm e… |
| train:756 | question | quasi_identifier | …Tôi sinh năm 197x, tôi bị bệnh nền hen suyễn mãn tính từ … |
| train:2297 | question | quasi_identifier | …ype 2, đã theo chữa trị và ổn định. Tôi sinh năm 196x (60 tuổi) có thể chích vaccine ngừa Cov… |
| train:2938 | question | quasi_identifier | …Tôi sinh 197x, chồng tôi sinh năm 197x. Chúng tôi ket… |
| train:2938 | question | quasi_identifier | …Tôi sinh 197x, chồng tôi sinh năm 197x. Chúng tôi ket hôn từ 201x. Lần sảy tha… |
| train:3187 | question | quasi_identifier | …Mình sinh năm 197x, àm IVF thất bại hai lần. Giờ mình muốn… |
| train:3646 | question | quasi_identifier | …Tôi có hai đứa con. Con gái sinh năm 199x, làm nghề du lịch. Con trai sinh năm 19… |

### phone_number

| Sample | Field | Category | Masked context |
|---|---|---|---|
| train:410 | answer | organization_contact | …rọn gói tại Vinmec xin liên hệ Hotline: 089x xxx xxx để được tư vấn và giải đáp hoặc bạn có … |
| train:1596 | answer | organization_contact | …rọn gói tại Vinmec xin liên hệ Hotline: 089x xxx xxx để được tư vấn và giải đáp hoặc bạn có … |
| train:2935 | answer | organization_contact | …hệ, đăng ký thông tin qua hotline VNVC (028 xxxx xxxx) ngay khi có thể được đáp ứng và cho ph… |
| train:3231 | answer | organization_contact | …ói tại Vinmec 2020 xin liên hệ Hotline: 089x xxx xxx để được tư vấn và giải đáp. Bạn có thể … |
| train:3546 | answer | organization_contact | …i tại Vinmec, vui lòng liên hệ Hotline: 089x xxx xxx để được tư vấn và giải đáp hoặc bạn có … |
| train:3679 | answer | organization_contact | … phương hoặc của Bộ Y tế (số điện thoại 190x xxxx hoặc 190x xxxx) để được tư vấn và đến n… |
| train:3679 | answer | organization_contact | …a Bộ Y tế (số điện thoại 190x xxxx hoặc 190x xxxx) để được tư vấn và đến ngay cơ sở y tế … |
| train:6471 | answer | organization_contact | …ói tại Vinmec 2020 xin liên hệ Hotline: 089x xxx xxx để được tư vấn và giải đáp hoặc em có t… |
| dev:444 | answer | organization_contact | …rọn gói tại Vinmec xin liên hệ Hotline: 089x xxx xxx để được tư vấn và giải đáp. Cảm ơn bạn … |
| dev:682 | answer | organization_contact | … mình, bạn có thể gọi điện đến tổng đài 028x xxx xxxx để đặt hẹn khám theo khung giờ mình mon… |

### self_introduced_name

| Sample | Field | Category | Masked context |
|---|---|---|---|
| train:4979 | question | personal_identifier | …Em tên H., năm nay 20 tuổi, bị teo tinh hoàn hai … |
| train:5755 | question | personal_identifier | …Tôi tên D., nay 33 tuổi, trước giờ bệnh chưa nghe … |

### full_name_pattern

| Sample | Field | Category | Masked context |
|---|---|---|---|
| test:942 | answer | personal_identifier | …Đ. T. T. V.. Con bạn có triệu chứng của tiêu chảy c… |

## Policy

- The dataset text is kept unchanged so that results stay comparable with published work on ViHealthQA.
- Findings are recorded in `pii_findings.jsonl` (masked, with offsets) for later filtering if required.
- Reports, error analyses and figures must not quote unmasked personal information.
