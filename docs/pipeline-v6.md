# V6 · Advanced video analysis and custom JSON

For custom fields, follow the [single-video JSON guide](../examples/video_review/README.md). The project step also works after V5. The optional visual pass below is specific to products.

## Optional visual pass

Use the close-up pass to identify a specific product, version or package.

V5 already checks brands in speech, caption, text and images. V6 adds a second pass with product boards and evidence crops.

## When to turn it on

Use the close-up pass when the brief needs at least one of these:

- Distinguish two versions of the same product.
- Read a label, volume or ingredient list.
- Compare packaging between a promoted item and a shelf item.
- Prove that a product is only visible in the background.

Do not use it for a general content brief. It costs time and storage.

## Commands

```sh
./run_video.command video.mp4 --out runs/clip --deep-products
./run_video.command video.mp4 --out runs/clip --ask-products
./run_video.command video.mp4 --out runs/clip --product-response reply.json
.venv/bin/python -m reverse_video.batch input --out runs/batch --deep-products
```

`--ask-products` asks once per group. `--deep-products` states the scope up front.

## Two-step contract

1. The mention round finishes. It sets `focus` only for details that need a closer look.
2. The machine writes `product_request.json` and product boards. The agent answers with `zoom` or a final decision.

If every focus item is null, V6 is skipped and the run stays valid.

Each product result needs `target` and `brand` that match the request. Copy the role of that target. Do not add a product that was not requested.

## Images

- Overview boards: WebP quality 80.
- Evidence crops: JPEG quality 94.
- Old V6 folders keep their original JPEG files. Do not rename or recompress them.

Open the paths in `product_request.json` or `products.image_files` in Q&A. Do not guess a file name.

## What changed in testing

On four clips with product details:

| | Manual V6 | Integrated V6 |
|---|---:|---:|
| Board cells | 655 | 201 |
| Agent opens | 34 | 20 |
| Image size | 3.80 MiB | 1.98 MiB |

Filtering brands to those discussed in the transcript cut another 48.9% and reduced 11 boards to 4. Integration matters more than compression.

## Limits

- A shelf can contain dozens of products. V6 reviews only targets in the request.
- Fast text still needs a higher `sample_fps`; V6 does not fix a missed second.
- A packaging claim needs a readable crop. A blurry frame is not proof.
