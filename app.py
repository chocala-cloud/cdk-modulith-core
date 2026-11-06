from pathlib import Path

from aws_cdk import App

DIST = Path(__file__).resolve().parent / "dist"


def build_app(dist: Path = DIST) -> App:
    app = App()
    return app


if __name__ == "__main__":
    build_app().synth()
