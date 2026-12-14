# Model và nguồn tải

| Model | Vai trò | Nguồn |
|---|---|---|
| Cohere Transcribe 2.0 full, khoảng 4 GiB | Chép lời và căn thời gian. Chạy CPU float32 | [CohereLabs trên Hugging Face, đúng phiên bản](https://huggingface.co/CohereLabs/cohere-transcribe-2.0/tree/48365bd792a8542f8a833ee468c261106a9dc80d) |
| BS-RoFormer Viperx 1297, khoảng 610 MiB | Tách giọng khi được yêu cầu | [Trọng số](https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/model_bs_roformer_ep_317_sdr_12.9755.ckpt) và [cấu hình YAML](https://raw.githubusercontent.com/TRvlvr/application_data/main/mdx_model_data/mdx_c_configs/model_bs_roformer_ep_317_sdr_12.9755.yaml) |

Chạy từ gốc DVI. Lệnh mặc định `.venv/bin/python download_models.py` tải Cohere vào models/cohere-full, bao gồm alignment_tokenizer. Có thể chép nguyên thư mục tương ứng từ máy đã cài. Dùng --check-only để kiểm đủ tệp và SHA-256 trọng số Cohere. Nếu kho yêu cầu đăng nhập, dùng tài khoản có quyền trên máy đích. Kiểm tra điều kiện sử dụng của từng model trước khi triển khai.

Lớp nhận dạng dựa trên [Transformers tại commit đã thử](https://github.com/huggingface/transformers/tree/4d3c8dcf9064055d92f5ff36b6b5e25706cb79c0). Các phiên bản có sẵn trên máy mới có thể khác. Giữ đúng tệp khóa và kiểm thử lại trên video có lời.

## Tùy chọn tách giọng

Mặc định --separation never. Nếu cần, dùng môi trường riêng và danh sách đầy đủ của máy Mac gốc. Một số gói thử nghiệm trong danh sách này có thể không có trên nền tảng khác.

```sh
uv venv --python 3.11 .venv-separation
uv pip install --python .venv-separation/bin/python -r requirements.lock.txt
.venv-separation/bin/python download_models.py --with-separator
.venv-separation/bin/python -m reverse_video input/clip.mp4 --out runs/thu_tach --separation always
```

Tệp phụ nằm trong models/separator. Lần đầu thư viện audio-separator có thể cần tải thêm cấu hình. Không cần tải model OCR, Pyannote hay OmniShotCut. Agent đọc ảnh được chọn.
