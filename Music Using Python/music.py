from midiutil import MIDIFile

# Configuration
tracks = 4
mf = MIDIFile(tracks)
tempo = 90
global_volume = 100
sections = {
    'Intro': 8,
    'Dark Theme': 8,
    'Struggle': 8,
    'Hope': 8,
    'Climax': 16,
    'Resolution': 8
}

# Setup tracks
for track in range(tracks):
    mf.addTrackName(track, 0, f"RE:Tale Track {track + 1}")
    mf.addTempo(track, 0, tempo)

# Assign instruments
mf.addProgramChange(0, 0, 0, 0)  # Track 0: Piano
mf.addProgramChange(1, 1, 0, 43)  # Track 1: Cello
mf.addProgramChange(2, 2, 0, 49)  # Track 2: String Ensemble
mf.addProgramChange(3, 9, 0, 0)  # Track 3: Drums (channel 10)

# Enhanced melody with variations and dynamics
melody_phrases = [
    # Intro (haunting)
    (62, 2, 90), (64, 2, 85), (65, 3, 95),
    (67, 4, 100), (69, 1, 90), (67, 1, 85), (65, 1, 80),
    (69, 2, 95), (71, 2, 100),

    # Dark Theme (sinister)
    (60, 2, 80), (62, 2, 85), (63, 3, 90),
    (65, 4, 95), (67, 1, 85), (65, 1, 80), (63, 1, 75),
    (67, 2, 90), (69, 2, 95),

    # Struggle (intense)
    (70, 1, 100), (72, 1, 105), (74, 2, 110),
    (72, 1, 100), (70, 1, 95), (69, 2, 90),
    (67, 1, 85), (65, 1, 80), (63, 1, 75), (62, 1, 70),
    (60, 2, 65), (58, 2, 60),

    # Hope (uplifting)
    (62, 2, 80), (64, 2, 85), (65, 3, 90),
    (67, 4, 95), (69, 1, 100), (71, 1, 105), (72, 1, 110),
    (74, 2, 115), (76, 2, 120)
]

# Bass line (Track 1)
bass_progression = [
    (50, 4), (45, 4), (48, 4), (43, 4),  # Intro
    (50, 2), (50, 2), (45, 2), (45, 2),  # Dark Theme
    (48, 1), (48, 1), (43, 1), (43, 1),  # Struggle
    (50, 4), (53, 4), (57, 4), (60, 4)  # Hope
]

# String harmonies (Track 2)
string_chords = [
    ([62, 65, 69], 4), ([60, 64, 67], 4),  # Intro
    ([62, 65, 69], 2), ([60, 64, 67], 2),  # Dark Theme
    ([58, 62, 65], 1), ([57, 60, 65], 1),  # Struggle
    ([62, 65, 69], 8), ([67, 71, 74], 8)  # Hope
]

# Drum patterns (Track 3, channel 9)
drum_pattern = [
    # Kick (36), Snare (38), Closed Hi-Hat (42)
    (36, 0, 1, 90), (42, 0, 0.5, 70),
    (42, 0.5, 0.5, 70), (38, 1, 1, 80),
    (42, 1.5, 0.5, 70), (36, 2, 1, 90),
    (42, 2.5, 0.5, 70), (42, 3, 0.5, 70),
    (38, 3.5, 0.5, 80)
]

# Add melody with dynamics (Track 0)
time = 0
for note in melody_phrases:
    pitch, duration, velocity = note
    mf.addNote(0, 0, pitch, time, duration, velocity)
    time += duration

# Add bass line (Track 1)
time = 0
for note in bass_progression:
    pitch, duration = note
    mf.addNote(1, 1, pitch, time, duration, 80)
    time += duration

# Add string chords (Track 2)
time = 0
for chord in string_chords:
    pitches, duration = chord
    for pitch in pitches:
        mf.addNote(2, 2, pitch, time, duration, 60)
    time += duration

# Add drums (Track 3)
pattern_length = 4  # Repeat every 4 beats
for measure in range(int(time / pattern_length)):
    for hit in drum_pattern:
        pitch, start, duration, velocity = hit
        t = measure * pattern_length + start
        mf.addNote(3, 9, pitch, t, duration, velocity)

# Add dynamic changes
for track in [0, 1, 2]:
    mf.addControllerEvent(track, track, 0, 7, 100)  # Initial volume
    mf.addControllerEvent(track, track, 16, 7, 120)  # Crescendo
    mf.addControllerEvent(track, track, 32, 7, 90)  # Diminuendo
    mf.addControllerEvent(track, track, 48, 7, 110)  # Build-up

# Add tempo changes
mf.addTempo(0, 16, 85)  # Slow down for dark theme
mf.addTempo(0, 32, 95)  # Speed up for struggle
mf.addTempo(0, 48, 100)  # Climax speed
mf.addTempo(0, 64, 90)  # Final slowdown

# Save the file
with open("RE_Tale_Cinematic.mid", "wb") as output_file:
    mf.writeFile(output_file)