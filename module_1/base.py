class GameBase():
    def __init__(self):
        self.name = "GameBase"
        self.version = "1.0"
        self.author = "Author Name"

    def start_game(self):
        print(f"Starting {self.name} version {self.version} by {self.author}")

    def end_game(self):
        print(f"Ending {self.name}. Thanks for playing!")