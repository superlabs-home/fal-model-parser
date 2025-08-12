TARGET_CATEGORIES = {
    "image-to-image",
    "image-to-video",
    "text-to-image",
    "text-to-video",
}

# Prices
IMAGE_COST_RULES = {
    "flux/dev": {"unit": "megapixel", "value": 0.03},
    "flux/pro": {"unit": "megapixel", "value": 0.05},
    "flux-general": {"unit": "megapixel", "value": 0.075},
    "flux-pro/v1.1": {"unit": "megapixel", "value": 0.04},
    "flux-lora": {"unit": "megapixel", "value": 0.035},
    "hidream-i1-dev": {"unit": "megapixel", "value": 0.03},
    "hidream-i1-fast": {"unit": "megapixel", "value": 0.01},
    "hidream-i1-full": {"unit": "megapixel", "value": 0.05},
    "fal-ai/stable-diffusion-v35-large": {"unit": "megapixel", "value": 0.065},
    "stable-diffusion": {"unit": "image", "value": 0.035},
    "imagen4/preview": {"unit": "image", "value": 0.04},
    "imagen4/preview/ultra": {"unit": "image", "value": 0.06},
    "flux-pro/v1.1-ultra": {"unit": "image", "value": 0.06},
    "imagen4/preview/fast": {"unit": "image", "value": 0.02},
    "flux-pro/kontext": {"unit": "image", "value": 0.04},
    "bria/text-to-image/3.2": {"unit": "image", "value": 0.04},
    "ideogram/v2": {"unit": "image", "value": 0.08},
    "aura-sr": {"unit": "compute_second", "value": 0.00125},
}

VIDEO_COST_RULES = {
    "hunyuan-video": {"unit": "video", "value": 0.4},
    "alibaba-wan-video": {"unit": "video", "value": 0.4},
    "minimax/video-01-live": {"unit": "video", "value": 0.5},
    "minimax/video-01/image-to-video": {"unit": "video", "value": 0.5},
    "wan-effects": {"unit": "video", "value": 0.35},
    "kling-video/v1.6/pro": {"unit": "video_second", "value": 0.1},
    "kling-video/v2/master": {"unit": "video_second", "value": 0.28},
    "wan-pro/image-to-video": {"unit": "video_second", "value": 0.16},
    "kling-video/v2.1/master/image-to-video": {"unit": "video_second", "value": 0.28},
    "kling-video/v2.1/standard/image-to-video": {"unit": "video_second", "value": 0.05},
    "kling-video/v2/master/text-to-video": {"unit": "video_second", "value": 0.28},
    "veo2/image-to-video": {"unit": "video_second", "value": 0.5},
    "bytedance/seedance/v1/pro/image-to-video": {"unit": "video_second", "value": 0.13},
    "minimax/hailuo-02/standard/text-to-video": {
        "unit": "video_second",
        "value": 0.045,
    },
}

ASPECT_RATIO_TO_SIZE = {
    "1:1": (1024, 1024),
    "16:9": (1280, 720),
    "9:16": (720, 1280),
    "4:3": (1024, 768),
    "3:4": (768, 1024),
    "3:2": (1200, 800),
    "2:3": (800, 1200),
    "21:9": (1440, 620),
    "9:21": (620, 1440),
}
