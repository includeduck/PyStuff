from turtle import Screen
from snake import Snake
from food import Food
from scoreboard import Scoreboard
import time


def main():
    screen = Screen()
    screen.setup(width=600, height=600)
    screen.bgcolor("black")
    screen.title("My Snake Game")
    screen.tracer(0)

    snake = Snake()
    food = Food()
    scoreboard = Scoreboard()

    screen.listen()
    screen.onkey(snake.up, "Up")
    screen.onkey(snake.down, "Down")
    screen.onkey(snake.left, "Left")
    screen.onkey(snake.right, "Right")

    game_is_on = True
    sleep_time = 0.1

    while game_is_on:
        screen.update()
        time.sleep(sleep_time)
        snake.move()

        # Food Collision
        if snake.head.distance(food) < 15:
            food.refresh()
            snake.extend()
            scoreboard.increase_score()
            sleep_time *= 0.95  # Speed up the game

        # Wall Collision
        if snake.head.xcor() > 580 or snake.head.xcor() < -580 or snake.head.ycor() > 300 or snake.head.ycor() < -300:
            game_is_on = False
            scoreboard.game_over()

        # Self-Collision
        for segment in snake.segments[1:]:
            if snake.head.distance(segment) < 10:
                game_is_on = False
                scoreboard.game_over()

    # Restart Option
    def restart_game():
        screen.clear()
        main()

    screen.listen()
    screen.onkey(restart_game, "r")
    screen.exitonclick()

main()