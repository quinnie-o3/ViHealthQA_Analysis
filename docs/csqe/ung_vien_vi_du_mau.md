# Ứng viên cho ví dụ mẫu CSQE tiếng Việt

5 câu hỏi lấy từ **tập train** của ViHealthQA (không dùng dev/test). Mỗi câu kèm **10 tài liệu BM25 trả về đầu tiên**, mỗi tài liệu đã cắt còn tối đa 128 từ – đúng như cách CSQE đưa tài liệu vào prompt.

Tiêu chí chọn ứng viên (tự động, cố định, có thể chạy lại): không có thông tin cá nhân theo bước quét PII; câu hỏi và câu trả lời chỉ xuất hiện một lần, không trùng hay gần trùng với dev/test; câu hỏi 12–45 tiếng; câu trả lời đúng dài 40–128 từ; câu trả lời đúng nằm ở hạng 2–10 của BM25 (ví dụ có ý nghĩa: LLM phải tự tìm ra tài liệu đúng, không phải luôn là tài liệu số 1).

Ký hiệu: **★ = câu trả lời đúng (của bác sĩ) cho câu hỏi này**. Các tài liệu khác là câu trả lời cho câu hỏi khác trong kho – có thể liên quan một phần hoặc không liên quan.

---

## Ứng viên 1 – `q_06429` (câu trả lời đúng ở hạng 3)

**Câu hỏi:** Trẻ sơ sinh đi tiểu ra màu hồng là dấu hiệu bệnh gì?

**1.** `doc_02685`

> Nếu trẻ đi tiểu ra máu hồng đỏ có dây dính, en nên khám bác sĩ sớm. Nếu bé tiểu ra dịch màu cà rốt nhạt, cảm thấy có lợn cợn bột nhỏ, toàn trạng bé hoàn toàn bình thường thì mẹ đừng lo. Mẹ ở nhà theo dõi bởi khi bé tiểu bình thường trong nước tiểu có thành phần cặn, khi gặp không khí cặn chuyển sang màu cà rốt.

**2.** `doc_06926`

> Thường xuyên kích thích đi tiểuCảm giác đau buốt và nóng rát khi đi tiểuĐi nhiều nhưng lượng nước tiểu ítNước tiểu có nhiều bọtNước tiểu màu hồng, màu đỏ hoặc màu cola - đây là dấu hiệu có máu trong nước tiểuNước tiểu có mùi nặngChồng bạn có triệu chứng viêm đường tiết niệu. Vì vậy, chồng bạn cần thăm khám bác sĩ chuyên khoa Tiết niệu để chẩn đoán và kê toa điều trị.

**3.** `doc_06370` ★ **CÂU TRẢ LỜI ĐÚNG**

> Việc bé tiểu ra có màu hồng bố mẹ nên xem nó hồng hay màu cam, sờ vào có độ nhám dưới tay hay chỉ là các sợi tơ huyết bám dính. Thông thường các em bé có thể tiểu ra tinh thể urat trong nước tiểu, tinh thể này kết hợp với không khí sẽ có màu carot và có bột nhám dưới tay khi chạm vào. Nếu đúng vậy bạn có thể yên tâm để nhà theo dõi.

**4.** `doc_09123`

> Trẻ sơ sinh xuất hiện mụn đỏ có mủ, khi mủ vỡ ra thì làn da bé đỏ tấy, bong da, sần sùi, có hiện tượng lan rộng sang vùng da khác là dấu hiệu giống với bệnh viêm da. Dù là nguyên nhân gì thì cũng sẽ ảnh hưởng đến bé. Bạn nên đưa bé đến bác sĩ da liễu khám, nếu cần thiết thì làm xét nghiệm phù hợp để hỗ trợ chẩn đoán và đưa ra hướng điều trị phù hợp bạn nhé.

**5.** `doc_05022` *(đã cắt còn 128 từ)*

> Trong cơ thể chúng ta, mật góp phần vào việc tạo ra màu sắc của phân, nên sự thiếu màu sắc của phân có thể là dấu hiệu của thiếu sự bài tiết của mật. Màu sắc phân cũng phụ thuộc vào những gì mà trẻ hấp phụ. Bình thường phân thường có màu vàng sáng, trẻ ăn sữa công thức thường phân có thể có màu vàng nâu hoặc nhạt không vàng sáng như phân của trẻ bú mẹ. Nên cần phải cho trẻ đi khám ngay nếu phân có màu trắng hoặc bạc màu. Bé nhà bạn được gần 6 tháng mà ăn sữa công thức mà thường xuyên đi ngoài phân xám, bạn có thể đổi sang loại sữa khác theo dõi màu sắc phân xem có thay đổi không. Nếu phân thường xuyên có màu sắc bất thường mẹ nên cho trẻ đến bác sĩ khám để được tư vấn khám và

**6.** `doc_08407`

> Tình trạng đau bụng đi ngoài xảy ra có thể do các nguyên nhân như: bị ngộ độc thực phẩm, rối loạn đường ruột, đại tràng co thắt, hoặc có thể nhiễm vi khuẩn, trực khuẩn, kí sinh trùng, nhiễm vi rút, . . . Đi ngoài ra máu là tình trạng đi ra phân lỏng, màu đen, màu đỏ sẫm hoặc có lẫn máu tươi. Ngoài ra ở một số trường hợp, trẻ có thể đi ngoài ra chất nhầy màu hồng có lẫn máu. Triệu chứng này thường đi kèm với một số biểu hiện khác ở đường tiêu hóa như: đau quặn bụng, sưng nóng hậu môn, buồn nôn, chán ăn, mệt mỏi, . . . Cháu thỉnh thoảng đại tiện có lẫn máu đỏ tươi cần xem cháu có bị trĩ hoặc nứt kẽ hậu môn, bệnh kiết lỵ, tiêu chảy do nhiễm khuẩn, polyp đại trực tràng, nếu tình trạng này kéo dài em nên có cháu đi kiểm tra chuyên khoa tiêu hóa để các bác sĩ thăm khám và đánh giá đầy đủ hơn em nhé.

**7.** `doc_02080`

> Sữa mẹ là thức ăn tuyệt vời nhất cho trẻ sơ sinh và trẻ nhỏ. Vậy nên trong trường hợp bất khả kháng không có sữa mẹ thì dùng sữa công thức. Trường hợp trẻ 1 tháng 23 ngày tuổi, trẻ sơ sinh đi ngoài phân lỏng, nhầy bọt, màu vàng và dịch nhầy như lòng trắng trứng gà thì rất có thể hệ tiêu hóa của trẻ có vấn đề rồi (ở đây bạn chưa nói rõ một ngày cháu đi ngoài mấy lần).

**8.** `doc_04697`

> Máu báo có thai thường có màu hồng hoặc nâu, nó là màu đỏ tươi và không có chứa dịch nhầy và không vón cục. Lượng máu báo thai ra rất ít, chỉ có vài giọt dính ở trên quần lót chỉ 1-2 ngày. Hiện có rất nhiều nguyên nhân gây nên hiện tượng chảy máu sau quan hệ như: viêm âm đạo, chu kỳ kinh nguyệt mới bắt đầu hoặc vừa kết thúc, loét bộ phận sinh dục. . .

**9.** `doc_05854`

> Bé có thể tiểu ra tinh thể urat trong nước tiểu, tinh thể này kết hợp với không khí sẽ có màu cà rốt và có bột nhám dưới tay khi chạm vào. Bạn cần tiếp tục theo dõi tình trạng đi tiểu ở trẻ.

**10.** `doc_03429` *(đã cắt còn 128 từ)*

> Vàng da sơ sinh là hiện tượng rất hay gặp trong giai đoạn sơ sinh, nhưng phần lớn là vàng da sinh lý. Trẻ 5 tuần tuổi vàng da nhẹ như chị mô tả dù kéo dài nhưng men gan bình thường, mức độ vàng nhẹ mà chủ yếu là tăng bilirubin gián tiếp (tỷ lệ bilirubin trực tiếp/ bilirubin toàn phần< 10%), bé vẫn bú tốt, tăng cân bình thường thì không nghĩ đến bệnh lý gan mật. Nếu bé da vàng sáng, đi ngoài phân vàng, tăng cân tốt thì không cần phải điều trị gì đặc hiệu. Vàng da sơ sinh chỉ nguy hiểm khi vàng da nặng trong 1 tuần đầu sau sinh vì có nguy cơ vàng da nhân não hoặc vàng da do bệnh lý gan mật. Những trường hợp vàng da kéo dài như thế này thường nguyên nhân do vàng da do sữa mẹ, nhưng trẻ vẫn cần bú mẹ để

---

## Ứng viên 2 – `q_00155` (câu trả lời đúng ở hạng 4)

**Câu hỏi:** Uống thuốc viêm tuyến tiền liệt nhưng tiểu nhiều, tiểu rắt, đau không hết có nên ngưng thuốc?

**1.** `doc_09358`

> Triệu chứng đái rắt là tình trạng đi tiểu lắt nhắt, nhiều lần nhưng lượng nước tiểu ra ít, hoặc nhỏ giọt. Nếu bị viêm bàng quang, niệu đạo thường kèm theo tiểu buốt, tiểu rắt . Nhưng đối với trường hợp của em thì tiểu không hết, cảm giác như còn đọng lại thì có nhiều nguyên nhân như: Viêm bàng quang, sỏi bàng quang, viêm tuyến tiền liệt, u xơ tiền liệt, bàng quang thần kinh. . . Vì vậy, bác sĩ khuyên em nên khám chuyên khoa nội hoặc ngoại tiết niệu để xác định chẩn đoán và điều trị. Cần thiết phải siêu âm, xét nghiệm máu, nước tiểu. . . không nên để kéo dài sẽ gây nhiễm trùng đường tiểu em nhé.

**2.** `doc_04265` *(đã cắt còn 128 từ)*

> Bí tiểu là tình trạng rối loạn đường tiểu, bệnh nhân cảm giác buồn tiểu nhưng không thể đi tiểu được, khi thăm khám thấy cầu bàng quang tuy nhiên nước tiểu không thoát được ra ngoài. Khi điều trị có thể bác sĩ sẽ chỉ định một số loại thuốc lợi tiểu bao gồm: Thuốc chẹn thụ thể Alpha là một nhóm thuốc dùng để điều trị các vấn đề về đường tiểu. Chúng có tác dụng giãn các cơ ở bàng quang và giảm các yếu tố cản trở dòng nước tiểu. Các loại thuốc này thường được sử dụng để điều trị các vấn đề xảy ra trong thời gian dài liên quan đến tình trạng bí tiểu, đặc biệt là bệnh phì đại tuyến tiền liệt. Thuốc ức chế 5-alpha-reductase. Thuốc ức chế 5-alpha-reductase giúp thu nhỏ kích thước tuyến tiền liệt, do đó chỉ được kê toa cho nam giới. Thuốc này có thể mất nhiều tuần, thậm chí nhiều tháng mới có hiệu quả, tùy vào thời gian

**3.** `doc_04458`

> Hoạt động đi tiểu bình thường không có các triệu chứng gắt buốt, hay tiểu nhiều lần, không đau nhức lỗ tiểu. Những triệu chứng tiểu rắt, nhức lỗ tiểu không hoàn toàn đặc hiệu cho bệnh lý viêm niệu đạo nên em cần đi khám ở các bác sĩ chuyên khoa để được điều trị thích hợp.

**4.** `doc_00155` ★ **CÂU TRẢ LỜI ĐÚNG**

> Trường hợp của em, sau khi uống thuốc 5 ngày mà không giảm, không rõ chẩn đoán viêm tuyến tiền liệt dựa vào kết quả gì. Bác sĩ khuyên em nên khám chuyên khoa nội hay ngoại tiết niệu. Bác sĩ sẽ xác định chẩn đoán và cho em siêu âm hệ tiết niệu, xét nghiệm máu, nước tiểu, thậm chí cấy nước tiểu tìm vi khuẩn và nhờ kháng sinh đồ để chọn kháng sinh thích hợp. Nếu trường hợp viêm tuyến tiền liệt thì phải điều trị kháng sinh lâu dài.

**5.** `doc_09096`

> Tiểu rắt, đau rát là triệu chứng của bệnh lý ở bàng quang, niệu đạo. Tuy nhiên, tiểu rắt thường không đơn độc mà đi kèm với các triệu chứng khác của đường tiết niệu như tiểu buốt (hiện tượng nóng rát, đau buốt khi đi tiểu), tiểu không hết hoặc mót tiểu liên tục. Nếu tình trạng bệnh kéo dài, bạn cần đi khám chuyên khoa Nội thận - Tiết niệu để xác định chẩn đoán và có phương pháp điều trị thích hợp, nếu không tình trạng nhiễm trùng sẽ nặng lên hoặc bệnh sẽ tái phát nhiều lần. Khi đến khám bác sĩ có thể cho bạn xét nghiệm máu, nước tiểu, đánh giá tình trạng nhiễm trùng, siêu âm, X Quang bụng. . . để xác định nguyên nhân. Ngoài ra, bạn nên uống nhiều nước trong ngày.

**6.** `doc_03117`

> Tiểu buốt, tiểu rắt là triệu chứng của viêm đường tiểu dưới. Việc bạn mua thuốc ở nhà thuốc không đảm bảo có kê đúng thuốc hay không. Ngoài ra, còn có những nguyên nhân khác gây viêm đường tiểu dưới ngoài nhiễm trùng thông thường. Nếu triệu chứng không cải thiện bạn nên đến khám chuyên khoa Tiết niệu để được thăm khám, điều trị cụ thể.

**7.** `doc_05677`

> Theo những triệu chứng bạn mô tả: Tiểu buốt, tiểu rắt, đau vùng thắt lưng. Siêu âm có bàng quang thành dày, không đều, nước tiểu có bạch cầu (Leuko) nhiễm trùng, có máu (Ery). Trường hợp của bạn điển hình là viêm bàng quang. Bác sĩ khuyên bạn nên đến khám bác sĩ chuyên khoa Tiết niệu để theo dõi điều trị tích cực, viêm đường tiết niệu hay gặp ở phụ nữ, nếu điều trị không tích cực dễ bị tái phát trở thành mãn tính. Bạn cũng nên uống nhiều nước trong ngày, không nên nín tiểu.

**8.** `doc_03986`

> Trong vòng 1 tháng sau phẫu thuật cắt đốt nội soi tuyến tiền liệt, việc tiểu ra máu là bình thường mặc dù bệnh nhân không làm việc nặng. Do đó bạn cũng không nên quá lo lắng, nghỉ ngơi, uống nhiều nước sẽ giảm dần. Nếu tiểu máu kèm theo tiểu rát buốt, tiểu khó thì anh cần đi kiểm tra lại sớm.

**9.** `doc_07171` *(đã cắt còn 128 từ)*

> Tiểu rắt là khái niệm để diễn tả tình trạng đi tiểu thường xuyên. Bệnh nhân bị tiểu rắt khi số lần đi tiểu đột ngột gia tăng hơn so với bình thường và cảm giác mắc tiểu này không kiểm soát được. Tiểu rắt gây ra nhiều phiền toái, ảnh hưởng đến chức năng bàng quang do bị kích thích nhiều lần liên tục. Tuy nhiên, tiểu rắt thường không đơn độc mà đi kèm với các triệu chứng khác của đường tiết niệu như tiểu buốt (hiện tượng nóng rát, đau buốt khi đi tiểu), tiểu không hết hoặc mót tiểu liên tục. Bên cạnh đó, một số triệu chứng đi kèm khác như: Thay đổi tính chất nước tiểu: Nước tiểu có màu đục, có dịch mủ và đôi khi kèm theo máu. Đau bụng dưới rốn hoặc đau rát khi quan hệ tình dục qua âm đạo. Đôi khi bệnh nhân sẽ có sốt cao, ớn lạnh nếu nguyên nhân gây tiểu rắt là do nhiễm trùng đường tiểu. Tiểu buốt và tiểu rắt thường do nhiễm khuẩn tiết niệu hoặc

**10.** `doc_01659`

> Tuyến tiền liệt là một trong phần hệ thống sinh sản của người đàn ông, nó nằm ở phía trước trực tràng và dưới bàng quang, bao quanh niệu đạo, qua đó nước tiểu chảy ra ngoài. Sau 10 năm phẫu thuật cắt bỏ tuyến tiền liệt đi tiểu không hết nước, tiểu nhiều lần cùng một lúc ở độ tuổi của bác và triệu chứng như vậy là chấp nhận được trên diễn tiến bệnh.

---

## Ứng viên 3 – `q_01488` (câu trả lời đúng ở hạng 7)

**Câu hỏi:** Tôi bị thiếu men G6PD có tiêm phòng vaccine Covid-19 được không? Nhờ bác sĩ tư vấn!

**1.** `doc_07058`

> Bệnh thiếu men G6PD là bệnh lý di truyền có các mức độ nặng nhẹ khác nhau. Nếu bệnh lý của bạn ở mức độ nhẹ và vừa, không phải can thiệp thì bạn vẫn tiêm chủng vaccine Covid-19 bình thường được. Tuy nhiên, nếu mức độ bệnh lý nặng cần phải truyền máu, bạn phải hoãn đến khi nào tình trạng ổn định trên 3 tháng mới tiêm chủng. Vì vậy, bạn có tiền sử thiếu men G6PD cần kiểm tra tình trạng bệnh lý của mình và mang kết quả khám tới cho bác sĩ khám sàng lọc trước tiêm. Bác sĩ sẽ xem tình trạng cụ thể của bạn để quyết định bạn có thể tiêm ngay hay tạm hoãn tiêm vaccine Covid-19.

**2.** `doc_08969` *(đã cắt còn 128 từ)*

> thiếu men G6PD (Glucose-6-phosphatase dehydrogenase) là một bệnh di truyền về men rất phổ biến ở người. Men G6PD được hồng cầu trong máu sản xuất, bình thường men này giúp bảo vệ hồng cầu khỏi bị tấn công bởi các chất oxy hóa. Khi trẻ bị thiếu men này, hồng cầu sẽ bị phá hủy do các chất oxy hóa có trong thức ăn (trong hạt đậu tằm, đặc biệt khi chưa nấu chín) hoặc một số thuốc gây ra tình trạng thiếu máu do tan huyết. Trẻ thiếu men G6PD gần như không có triệu chứng, và hầu hết không cần điều trị gì và phát triển như những trẻ bình thường khác. Cần tránh các loại thức ăn từ đậu và một số loại thuốc (con của bạn nên được đi khám khi có bệnh và phải thông báo cho bác sĩ biết bé có thiếu men G6PD để hạn chế sử dụng

**3.** `doc_00895`

> Bé bị thiếu men G6PD vẫn có thể tiêm được vaccine 6 trong 1 bình thường nhé. Còn những loại vacxin khác bạn muốn cho bé tiêm theo tiêm chủng mở rộng thì cần phải theo dõi tình hình sức khỏe của bé nhé

**4.** `doc_00540` *(đã cắt còn 128 từ)*

> Thiếu men G6PD là một trong số những bệnh di truyền phổ biến. Vì là bệnh di truyền nên hiện chưa điều trị được. Hiện trên thế giới thống kê cho thấy có đến 400 triệu người mắc bệnh này. Men G6PD được hồng cầu sản sinh ra giúp bảo vệ hồng cầu khỏi bị tấn công bởi chất oxy hóa . Thiếu men G6PD hồng cầu sẽ bị phá hủy bởi chất oxy hóa và gây ra tình trạng thiếu máu do tan huyết. Trẻ sau sinh bị vàng da nặng do thiếu men G6PD sẽ gây ra nhiều tổn thương nặng như gây bại não, chậm phát triển tinh thần và vận động. Bên cạnh đó nếu không được điều trị đúng, tình trạng thiếu máu tan huyết kéo dài cùng với vàng da sơ sinh sẽ là vấn đề nghiêm trọng mà trẻ thiếu men G6PD phải đối mặt. Bởi vậy nếu phát hiện trẻ bị thiếu men G6PD

**5.** `doc_04671` *(đã cắt còn 128 từ)*

> Xét nghiệm máu gót chân là biện pháp sàng lọc các bệnh lý rối loạn bẩm sinh, đang được áp dụng trên các nước tiên tiến trên thế giới và Việt Nam giúp phát hiện sớm và điều trị kịp thời các bệnh lý rối loạn chuyển hóa. Kết quả xét nghiệm máu gót chân của bé nhà chị mà nghi ngờ thiếu men G6PD thì chị nên cho bé đi kiểm tra lại bằng xét nghiệm máu xem. Nếu kết quả vẫn bị thiếu men G6PD thì mẹ bé cũng không cần lo lắng quá. Bệnh thiếu men G6PD tuy không có thuốc điều trị được nhưng hoàn toàn có thể phòng được, vì khi cơ thể của bé dùng một số loại thức ăn (ví dụ: đậu tằm) hoặc một số loại thuốc (ví dụ: kháng sinh chloramphenicol, nhóm sulfamid) thì mới biểu hiện bệnh: thiếu máu tan máu cấp, vàng da. Bệnh lý này di truyền lặn trên nhiễm sắc thể X (

**6.** `doc_04325` *(đã cắt còn 128 từ)*

> G6PD là từ viết tắt của Glucose-6-phosphate Dehydrogenase. Men (enzym) G6PD là một trong các loại men luôn được sản sinh trong mọi tế bào ở người bình thường. Đây là chất xúc tác quan trọng cho các phản ứng chuyển hóa trong tế bào và đặc biệt quan trọng đối với hồng cầu. Thiếu men G6PD dẫn đến thiếu glutathione - là chất chống oxy hóa có chức năng bảo vệ màng tế bào hồng cầu chống các tác nhân oxy hóa có trong một số thuốc, thức ăn, tác nhân bệnh truyền nhiễm. Nếu lượng glutathione giảm, các men và protein sẽ bị hư hại do bị oxy hóa dẫn đến tế bào hồng cầu bị hỏng, mất chức năng và vỡ ra. Đây là một bệnh lý bẩm sinh di truyền trên nhiễm sắc thể X nên bé trai sẽ bị nhiều hơn bé gái. Cha mẹ cần nhớ những điều sau khi có con bị thiếu men G6PD: Không

**7.** `doc_01482` ★ **CÂU TRẢ LỜI ĐÚNG**

> Thiếu men G6PD là bệnh lý di truyền nó có các mức độ nặng nhẹ khác nhaunếu bạn ở mức độ nhẹ và vừa không phải can thiệp thì bạn vẫn tiêm chủng bình thường được. Nếu mức độ nặng phải truyền máu, bạn phải hoãn tiêm chủng đến khi nào tình trạng ổn định trên 3 tháng mới tiêm chủng. Vì vậy, khi bạn có tiền sử thiếu men G6PD, bạn cần kiểm tra tình trạng bệnh lý của mình và mang kết quả khám tới cho bác sĩ khám sàng lọc để bác sĩ xem tình trạng cụ thể của bạn để quyết định cho bạn có thể tiêm ngay hay tạm hoãn tiêm.

**8.** `doc_01831`

> Chỉ số bình thường của men G6PD là 6. 97-20. 5 U/gHb. Bác sĩ không rõ đơn vị bạn đưa ra của chỉ số xét nghiệm nên chưa thể kết luận được bé có thiếu hay không.

**9.** `doc_04177`

> Bác sĩ tư vấn bạn nên mang kết quả xét nghiệm men G6pd đến Khối Di truyền Y học thuộc Hệ thống Y tế Vinmec để bác sĩ đọc kết quả và tư vấn kỹ hơn nhé. Có thể bạn đang hiểu lầm kết quả xét nghiệm men G6pd.

**10.** `doc_07876`

> G6PD để sàng lọc bệnh thiếu men G6PD trên màng hồng cầu, nghi ngờ bệnh khi kết quả thấp hơn ngưỡng tham chiếu. 17-OHP để sàng lọc bệnh tăng sản thượng thận bẩm sinh, nghi bệnh nếu kết quả cao hơn ngưỡng tham chiếu.

---

## Ứng viên 4 – `q_03228` (câu trả lời đúng ở hạng 4)

**Câu hỏi:** Bé mọc 2 răng cửa thưa và lệch liệu có cách nào khắc phục không?

**1.** `doc_07524`

> Thông thường theo mốc mọc răng thì 14 tháng đã có 4 răng cửa và đang mọc răng hàm sữa. Như vậy con bạn chậm mọc răng. Bạn nên cho bé đến cơ sở y tế khám để được xem xét các vấn đề như mầm răng sữa, hàm lợi và xem bé có thiếu canxi, vitamin D hay không bạn nhé!

**2.** `doc_02273`

> Trường hợp bé 17 tháng mới mọc 4 chiếc răng cửa là dấu hiệu trẻ mọc răng chậm. Mẹ cho bé bổ sung Vitamin D và chế độ ăn giàu canxi: tôm, cua, trứng, sữa. . . Mẹ có thể cho con dùng dụng cụ tập cắn và ăn thức ăn thô

**3.** `doc_02127` *(đã cắt còn 128 từ)*

> Trẻ sẽ bắt đầu nhú chiếc răng đầu tiên vào khoảng tháng tuổi thứ 6 và cơ bản mọc đầy đủ vào khoảng 2 tuổi hoặc 2 tuổi rưỡi. Tuy nhiên, không phải đứa trẻ nào cũng có lịch trình mọc răng đều như vậy. Có những trẻ răng mọc rất sớm nhưng cũng có những trẻ đã hơn 1 tuổi mà vẫn chưa có dấu hiệu mọc răng. Vậy tại sao trẻ mọc răng chậm dù được ăn uống đầy đủ dinh dưỡng? Ở mỗi trẻ tiến trình mọc răng hoàn toàn khác nhau, có trẻ mọc răng sớm, có trẻ mọc răng muộn. Số răng của trẻ thông thường bằng số tháng tuổi trừ đi 4. Bình thường khi trẻ được 6 tháng tuổi, chiếc răng đầu tiên sẽ mọc. Trẻ bắt đầu mọc răng cửa hàm dưới trước tiên rồi đến răng cửa hàm trên, tiếp theo là răng

**4.** `doc_03208` ★ **CÂU TRẢ LỜI ĐÚNG**

> Mẹ nên chờ thêm các răng khác mọc lên có thể sẽ chỉnh trục răng đang mọc trước mẹ nhé. Sau khi các răng bên cạnh mọc mà răng cháu vẫn còn thưa thì lúc đó mới chỉnh nha đóng khoảng mẹ nhé.

**5.** `doc_02845`

> Nếu cháu trên 6 tháng, phần lợi hàm trên in hình rõ 2 răng cửa có thể là những biểu hiện của mọc răng. Tuy nhiên sốt, lười ăn, khó chịu cũng có thể do nguyên nhân khác như viêm niêm mạc miệng hay chớm viêm họng. Vậy bạn nên cho con khám bác sĩ nếu bé còn sốt nhé.

**6.** `doc_08177`

> Một trong những nguyên nhân làm răng cửa vĩnh viễn mọc chen chúc là xương hàm không đủ chỗ cho răng vĩnh viễn mọc ngay ngắn trên cung hàm. Một trong cách điều trị là nong hàm để kéo xương hàm ra, lấy chỗ cho răng vĩnh viễn mọc lên đều. Tuy nhiên, không phải trẻ nào nong hàm cũng là hợp lý. Chị nên cho con đi khám tại cơ sở y tế có chuyên khoa Răng hàm mặt hoặc một trong các bệnh viện thuộc Hệ thống Y tế Vinmec. Khi gặp con, nhìn khuôn mặt, kết hợp với khám, chụp phim xác định có hẹp hàm không, bác sĩ chỉnh nha sẽ tư vấn cụ thể về cách thức cũng như chi phí điều trị. Nếu phải nong hàm thì chị nên cho con đi khám sớm để tránh tuột mất thời gian vàng nong hàm cho con.

**7.** `doc_03677`

> Thông thường theo trình tự mọc răng sữa của bé bắt đầu từ 6 tháng và kết thúc 30 tháng, mỗi bé có thể chênh lệch nhau về thời gian mọc nhưng không quá 1 năm. Bé 16-18 tháng tuổi sẽ mọc 4 răng nanh sữa, từ 18-20 tháng bé sẽ mọc 4 răng hàm sữa cuối cùng. Tuy nhiên vì một lý đó nào đó như nguyên nhân di truyền hoặc do cấu trúc răng làm cho răng bé mọc chậm, nhưng không chậm quá 1 năm. Trẻ 16 tháng sưng lợi nhưng chưa mọc răng hàm bạn không nên quá lo lắng về thời gian mọc răng của bé, nhưng cũng đừng quên cho bé khám răng định kỳ để bác sĩ chăm sóc và điều trị những bất thường về răng miệng của bé.

**8.** `doc_00846`

> tuổi mọc răng cửa sữa của trẻ từ 6-12 tháng. Có nhiều lý do khiến răng mọc muộn. Tốt nhất, bạn nên đưa con đi khám chuyên khoa Răng - Hàm - Mặt để được tư vấn kỹ hơn bạn nhé.

**9.** `doc_03843` *(đã cắt còn 128 từ)*

> 2 chiếc răng hàm dưới mọc lệch của con nên nhổ càng sớm càng tốt nếu việc nhổ răng là an toàn để tránh các biến chứng do răng khôn mọc lệch gây ra. Về 2 chiếc răng khôn hàm trên, con có thể không cần phải nhổ cùng lúc với răng khôn hàm dưới. Tuy nhiên, sau một thời gian nữa các răng khôn hàm trên sẽ bị dài ra do không có răng đối diện chạm vào khi ăn nhai. Khi đó, thức ăn sẽ giắt ở kẽ răng giữa răng khôn và răng phía trước gây hôi miệng, viêm lợi và sâu răng. Việc răng bị thòng dài xuống cũng gây khó chịu hoặc đau ở lợi phía dưới do răng thường dài cắn chạm vào. Vì vậy, việc nhổ nốt 2 chiếc răng khôn hàm trên, con cũng nên cân nhắc để tránh những khó chịu sẽ xảy ra

**10.** `doc_05111`

> Thông thường, răng số 8 là răng mọc sau cùng khoảng 18-25 tuổi, nếu cung hàm không đủ chỗ cho răng mọc thì gây cho răng mọc ngầm, lệch, tạo điều kiện nhồi nhét thức ăn, sâu răng, viêm quanh răng hoặc sang chấn niêm mạc loét chợt. Vì vậy khi mọc răng khôn mà có các tình trạng như trên thì bác sĩ khám chỉ định nhổ răng. Trường hợp bạn đã nhổ răng số 8 hàm trên, nếu có răng khôn hàm dưới mà mọc thẳng, vệ sinh răng miệng bình thường, không gây biến chứng gì thì không cần phải nhổ.

---

## Ứng viên 5 – `q_01082` (câu trả lời đúng ở hạng 2)

**Câu hỏi:** Trẻ xét nghiệm TSH chỉ số bình thường nhưng kết quả xét nghiệm máu bất thường có bị bệnh suy giáp hay không?

**1.** `doc_04489` *(đã cắt còn 128 từ)*

> Các chỉ số xét nghiệm TSH, FT3, FT4 bạn hỏi thường được chỉ định cùng nhau để chẩn đoán các bệnh lý về tuyến giáp. Tuyến giáp là một tuyến nhỏ, có hình bướm nằm ở trước cổ. Chức năng chính của tuyến giáp là sản xuất hormon điều hòa hoạt động của các tế bào và của các mô cơ quan trong cơ thể. Khoảng tham chiếu của tuyến giáp như bạn đã ghi. Khoảng tham chiếu này có thể khác nhau tùy thuộc từng phòng xét nghiệm. Khi chỉ số TSH cao và FT4 thấp cảnh báo suy giáp nguyên phát do bệnh ở tuyến giáp như Hashimoto. Chỉ số TSH thấp và FT4 thấp cảnh báo suy giáp thứ phát do bệnh liên quan đến tuyến yên hoặc do sự phản ứng của các bệnh không phải ở tuyến giáp. Chỉ số TSH thấp và FT4 cao cho thấy bệnh nhân bị bệnh cường giáp,

**2.** `doc_01078` ★ **CÂU TRẢ LỜI ĐÚNG**

> Kết quả xét nghiệm các hormon của trẻ sơ sinh đôi khi vẫn còn ảnh hưởng bởi hormone của mẹ, chỉ số kết quả xét nghiệm bình thường thay đổi theo từng Labo. Vì thế các trường hợp bé nhà bạn làm xét nghiệm có nghi ngờ mắc bệnh thì bạn nên tái khám với bác sĩ Nội tiết Nhi sau 1 -2 để có kết quả chẩn đoán xác định. Một số rất ít trẻ bị suy giáp bẩm sinh nếu được điều trị sớm sẽ có kết quả tốt như trẻ bình thường nên mẹ không nên quá lo lắng.

**3.** `doc_00053` *(đã cắt còn 128 từ)*

> Trong các nhóm bệnh nằm trong sàng lọc sơ sinh thường được các bác sĩ khuyến cáo và chỉ định, TSH là một xét nghiệm quan trọng trong nhận định đánh giá ban đầu các bệnh lý tuyến giáp. Xét nghiệm TSH ở trẻ sơ sinh (thường được lấy máu sau 72 giờ sau sinh) giúp các bác sĩ lâm sàng đánh giá được bệnh lý suy giáp bẩm sinh sớm ở trẻ. TSH được tiết ra bởi tế bào ưa kiềm ở thùy trước tuyến yên và được tiết theo nhịp ngày đêm. Việc tiết TSH (thyrotropic hormone) từ tuyến yên là cơ chế điều hòa trung tâm cho tác dụng sinh học của nội tiết tố tuyến giáp. TSH có tác động kích thích trong tất cả giai đoạn hình thành và bài tiết nội tiết tố tuyến giáp. Ngay cả những thay đổi rất nhỏ trong nồng độ của nội tiết tố tuyến giáp tự do cũng có thể dẫn đến sự thay đổi ngược lại rất lớn về

**4.** `doc_09782`

> TSH là hormon do tuyến yên tiết ra có vai trò điều phối hoạt động bài tiết hormon của tuyến giáp. TSH tăng cao gợi ý cho thấy hoạt động bài tiết hormon tại tuyến giáp bị thiếu hụt. Trường hợp của bạn TSH tăng cao nhưng chỉ số T3, T4 bình thường phù hợp với chẩn đoán suy giáp dưới lâm sàng. Vì vậy, với thắc mắc bác sĩ khuyên bạn nên khám kiểm tra bệnh tuyến giáp để chẩn đoán các bệnh nhé.

**5.** `doc_02789`

> Trong trường hợp bị cường giáp thì xét nghiệm chỉ số TSH sẽ giảm, FT3 và FT4 sẽ tăng. Trường hợp này xét nghiệm cường giáp TSH giảm (0.005) nhưng chỉ số FT4 (7.77) giảm nhẹ thì bạn nên khám chuyên khoa nội tiết để khám làm thêm xét nghiệm chi tiết.

**6.** `doc_05659`

> Trong trường hợp bướu giáp, người bệnh có thể bị cường giáphoặc suy giáp. Nếu cường giáp thì xét nghiệm: TSH giảm, T4 tăng. Trường hợp suy giáp thì TSH tăng và T4 giảm. Trường hợp của em thì TSH giảm và T4 giảm, trường hợp này hiếm gặp, tình trạng suy giáp thứ phát.

**7.** `doc_07349`

> Kết quả xét nghiệm: chỉ số Neutrophile 66. 70; Eosinophile 0. 37; Mpv 5. 39: các kết quả này trong giới hạn bình thường. Glucose 6. 51 hơi cao hơn bình thường một chút thôi, nhưng không có nghĩa là bạn bị bệnh. Đường máu có thể tăng nếu bạn ăn trước khi lấy máu làm xét nghiệm, hoặc tối hôm trước bạn ăn tinh bột nhiều hơn, hoặc ăn hoa quả ngọt, uống nước ngọt. . .

**8.** `doc_05383`

> kết quả TSH khi làm sàng lọc sơ sinh giúp đánh giá nguy cơ suy giáp bẩm sinh. Kết quả tăng trên 20 mới nghi ngờ, kết quả của em bé mình bình thường bạn nhé

**9.** `doc_09216`

> Xét nghiệm bạn hỏi thuộc xét nghiệm tổng phân tích tế bào máu ngoại vi. Các chỉ số MCV: 90, 4 ; chỉ số MCH: 30, 5 ; chỉ số MCHC: 337 thể hiện hồng cầu bình sắc, kích thước trung bình. Số lượng tiểu cầu 286 và số lượng bạch cầu 6. 2 đều trong giới hạn bình thường. Chỉ số phân tích tế bào máu cho thấy bạn bị tan máu bẩm sinh nếu kết quả nằm ngoài giá trị sau: MCV bình thường 85-95 fl. MCH bình thường 28-32pg. MCHC bình thường là 320-360g/l. Với kết quả xét nghiệm của bạn thì ít nghĩ tới bạn thuộc nhóm người bị tan máu bẩm sinh. Tuy nhiên, để phát hiện tan máu bẩm sinh mời bạn đến cơ sở y tế làm xét nghiệm di huyết sắc tố.

**10.** `doc_07759`

> Em đang điều trị cường giáp mà xét nghiệm hiện tại chỉ số TSH trong giới hạn bình thường có nghĩa là em đã bình giáp. Còn xét nghiệm T3, T4 mỗi máy sẽ có khoảng tham chiếu chỉ số xét nghiệm riêng. Em đối chiếu T3, T4 vẫn trong khoảng tham chiếu bình thường thì có nghĩa là bệnh cường giáp của em đã điều trị ổn định hiện tại là bình giáp.
