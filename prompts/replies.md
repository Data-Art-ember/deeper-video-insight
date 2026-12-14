# Mẫu phiếu cho Agent

Các giá trị dưới đây chỉ minh họa. Dùng đúng mã và mốc trong yêu cầu hiện tại. Gửi mỗi lần một đối tượng JSON, không kèm Markdown.

## Xin thêm ảnh

```json
{"request_id":"ID","source_sha256":"SHA","reviewer":"Agent","decision":"needs_visual","summary":"Chữ trên nhãn còn mờ.","windows":[{"start":2,"end":3,"sample_fps":2,"evidence_refs":[],"question":"Nhãn ghi tên gì?"}]}
```

Nếu cần tìm mốc trước thì dùng decision là moments, bỏ windows. Các mã trong evidence_refs của windows chỉ lấy từ transcript giao với khoảng đang xin.

## Chốt nội dung cho ví dụ giả định dài 5 giây

```json
{
  "request_id":"ID","source_sha256":"SHA","reviewer":"Agent","decision":"sufficient",
  "summary":"Người đăng nhận xét kem A thấm nhanh.",
  "beats":[{"start":0,"end":5,"role":"info","text":"Chia sẻ cảm nhận về kem A.","refs":["transcript_000000","survey_0"]}],
  "analysis":{"audio_role":"relevant","entities":[{"name":"A","role":"Sản phẩm được nhận xét","packaging":"Tuýp trắng","confidence":"confirmed","refs":["survey_0","transcript_000000"]}],"observations":[{"kind":"visual","text":"Tuýp trắng trên tay.","refs":["survey_0"]}],"limitations":"Chưa rõ khối lượng."},
  "mentions":{"items":[{"brand":"A","role":"review","basis":"voice","subject":"Độ thấm của kem","sentiment":"positive","reason":"Khen thấm nhanh","refs":["transcript_000000"],"focus":"Kiểm tra khối lượng tuýp kem A"}],"limitations":""}
}
```

Nếu đủ thông tin thì để focus bằng null. Nếu chưa xác nhận hãng nào, dùng items rỗng và nêu lý do trong limitations. Nếu thiếu bằng chứng cho cả video thì dùng uncertain. Không gán mã giả để đủ trường.

## V6 khi đã có mục tiêu

Đọc target trong product_request.json. Sao chép đúng tên hãng, vai trò và mã. Ví dụ zoom, các số vùng lần lượt là tỷ lệ trái, trên, rộng, cao.

```json
{"request_id":"ID","source_sha256":"SHA","reviewer":"Agent","decision":"zoom","target":"m0","brand":"A","window":{"start":2,"end":2.6,"region":[0.1,0.1,0.7,0.7]}}
```

Khi đã xem ảnh cận, lấy mã mới nhất từ product_request.json và đúng mã ô trong evidence.

```json
{"request_id":"ID_MOI","source_sha256":"SHA","reviewer":"Agent","decision":"sufficient","summary":"Tuýp kem A 50 g","limitations":"Chỉ xác minh tuýp đang cầm.","entities":[{"target":"m0","brand":"A","name":"Kem A","role":"review","packaging":"Tuýp 50 g","confidence":"confirmed","refs":["products_MA_BANG_0"]}]}
```
