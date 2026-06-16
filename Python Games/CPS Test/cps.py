import pygame
import time

# Initialize Pygame
pygame.init()

# Set up display
width, height = 800, 600
window = pygame.display.set_mode((width, height))
pygame.display.set_caption("Click Speed Test")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# Font
font = pygame.font.SysFont("Arial", 36)

# Time frame (in seconds)
time_frame = 10
start_time = time.time()

# Click counter
click_count = 0

# Clock to control FPS
clock = pygame.time.Clock()

# Main loop
running = True
while running:
    current_time = time.time()
    elapsed_time = current_time - start_time

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            break
        if event.type == pygame.MOUSEBUTTONDOWN:
            click_count += 1

    if elapsed_time >= time_frame:
        running = False

    # Calculate CPS
    cps = click_count / elapsed_time if elapsed_time > 0 else 0

    # Clear screen
    window.fill(BLACK)

    # Render text
    elapsed_text = font.render(f"Time: {elapsed_time:.2f} s", True, WHITE)
    click_text = font.render(f"Clicks: {click_count}", True, WHITE)
    cps_text = font.render(f"CPS: {cps:.2f}", True, WHITE)

    # Blit text
    window.blit(elapsed_text, (50, 50))
    window.blit(click_text, (50, 100))
    window.blit(cps_text, (50, 150))

    # Update display
    pygame.display.update()
    clock.tick(60)

# Final output
pygame.quit()
print(f"\n--- Click Speed Test Result ---")
print(f"Total time: {time_frame:.2f} seconds")
print(f"Total clicks: {click_count}")
print(f"Average CPS: {click_count / time_frame:.2f}")