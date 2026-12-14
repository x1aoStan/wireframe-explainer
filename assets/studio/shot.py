"""Change the canvas and timing for the brief. All times use seconds."""

WIDTH, HEIGHT, SAMPLES_PER_AXIS = 1920, 1080, 2
SECONDS, FPS = 6, 30
SAMPLES = [SECONDS * f for f in (0, 0.25, 0.5, 0.75)] + [SECONDS - 1 / FPS]
BACKGROUND = (0.009, 0.021, 0.046)
BLOOM = 0.53
