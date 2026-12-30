"""Launch THE LAST PATIENT."""

from ursina import Ursina, window, color

from src.game_manager.game import Game
from src.environment.visuals import Atmosphere
from src.environment.doors import DoorAnimator


def main() -> None:
    app = Ursina(title="THE LAST PATIENT", development_mode=False)
    window.borderless = False
    window.color = color.rgb32(8, 12, 18)
    game = Game()
    DoorAnimator(game)
    Atmosphere(game)
    app.run()


if __name__ == "__main__":
    main()
