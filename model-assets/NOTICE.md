# Bundled OpenCV Zoo weights

- **YuNet**, `face_detection_yunet_2023mar.onnx`. Source: OpenCV Zoo's [YuNet directory](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet). The upstream MIT license is reproduced in `LICENSE-face_detection_yunet.txt`. SHA-256: `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`.
- **SFace** (INT8 weights), `face_recognition_sface_2021dec_int8.onnx`. Source: OpenCV Zoo's [SFace directory](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface). The upstream Apache 2.0 license is reproduced in `LICENSE-face_recognition_sface.txt`. SHA-256: `2b0e941e6f16cc048c20aee0c8e31f569118f65d702914540f7bfdc14048d78a`.

The ONNX files are unmodified. The app runs inference on the same computer as Django. It does not include any sample portraits or training data.
