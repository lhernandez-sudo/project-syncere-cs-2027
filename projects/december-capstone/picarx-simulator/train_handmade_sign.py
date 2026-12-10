"""Locally fine-tune a small detector on a YOLO-format labeled sign dataset.

Advanced instructor tool, normally run on the laptop rather than the Pi.
Keep captured classroom photos, labels and generated weights outside Git.
"""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--base', default='yolo11n.pt')
    parser.add_argument('--epochs', type=int, default=45)
    args = parser.parse_args()
    if not args.data.is_file() or not 1 <= args.epochs <= 100:
        parser.error('Provide an existing labeled dataset YAML and 1–100 epochs.')
    from ultralytics import YOLO, settings
    import torch
    settings.update({key: False for key in ('sync', 'hub', 'wandb', 'mlflow',
        'clearml', 'comet', 'dvc', 'neptune', 'raytune', 'tensorboard', 'platform') if key in settings})
    torch.set_num_threads(6)
    model = YOLO(args.base)
    def stable_batch_norm(trainer):
        for module in trainer.model.modules():
            if isinstance(module, torch.nn.BatchNorm2d):
                module.eval()
    model.add_callback('on_train_batch_start', stable_batch_norm)
    model.train(data=str(args.data.resolve()), epochs=args.epochs,
        imgsz=320, batch=8, device='cpu', workers=0, freeze=10,
        optimizer='AdamW', lr0=0.00015, patience=0, warmup_epochs=0, seed=42,
        degrees=10, translate=0.05, scale=0.25, fliplr=0, flipud=0,
        mosaic=0.3, close_mosaic=5, hsv_v=0.3, hsv_s=0.3,
        project=str(args.output.resolve()), name='handmade-stop', plots=True)


if __name__ == '__main__':
    main()
