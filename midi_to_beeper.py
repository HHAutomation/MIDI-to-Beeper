import mido
from mido import MidiFile

NOTE_NAMES = {
    31: 'NOTE_B0', 33: 'NOTE_C1', 35: 'NOTE_CS1', 37: 'NOTE_D1', 39: 'NOTE_DS1',
    41: 'NOTE_E1', 44: 'NOTE_F1', 46: 'NOTE_FS1', 49: 'NOTE_G1', 52: 'NOTE_GS1',
    55: 'NOTE_A1', 58: 'NOTE_AS1', 62: 'NOTE_B1', 65: 'NOTE_C2', 69: 'NOTE_CS2',
    73: 'NOTE_D2', 78: 'NOTE_DS2', 82: 'NOTE_E2', 87: 'NOTE_F2', 93: 'NOTE_FS2',
    98: 'NOTE_G2', 104: 'NOTE_GS2', 110: 'NOTE_A2', 117: 'NOTE_AS2', 123: 'NOTE_B2',
    131: 'NOTE_C3', 139: 'NOTE_CS3', 147: 'NOTE_D3', 156: 'NOTE_DS3', 165: 'NOTE_E3',
    175: 'NOTE_F3', 185: 'NOTE_FS3', 196: 'NOTE_G3', 208: 'NOTE_GS3', 220: 'NOTE_A3',
    233: 'NOTE_AS3', 247: 'NOTE_B3', 262: 'NOTE_C4', 277: 'NOTE_CS4', 294: 'NOTE_D4',
    311: 'NOTE_DS4', 330: 'NOTE_E4', 349: 'NOTE_F4', 370: 'NOTE_FS4', 392: 'NOTE_G4',
    415: 'NOTE_GS4', 440: 'NOTE_A4', 466: 'NOTE_AS4', 494: 'NOTE_B4', 523: 'NOTE_C5',
    554: 'NOTE_CS5', 587: 'NOTE_D5', 622: 'NOTE_DS5', 659: 'NOTE_E5', 698: 'NOTE_F5',
    740: 'NOTE_FS5', 784: 'NOTE_G5', 831: 'NOTE_GS5', 880: 'NOTE_A5', 932: 'NOTE_AS5',
    988: 'NOTE_B5', 1047: 'NOTE_C6', 1109: 'NOTE_CS6', 1175: 'NOTE_D6', 1245: 'NOTE_DS6',
    1319: 'NOTE_E6', 1397: 'NOTE_F6', 1480: 'NOTE_FS6', 1568: 'NOTE_G6', 1661: 'NOTE_GS6',
    1760: 'NOTE_A6', 1865: 'NOTE_AS6', 1976: 'NOTE_B6', 2093: 'NOTE_C7', 2217: 'NOTE_CS7',
    2349: 'NOTE_D7', 2489: 'NOTE_DS7', 2637: 'NOTE_E7', 2794: 'NOTE_F7', 2960: 'NOTE_FS7',
    3136: 'NOTE_G7', 3322: 'NOTE_GS7', 3520: 'NOTE_A7', 3729: 'NOTE_AS7', 3951: 'NOTE_B7',
    4186: 'NOTE_C8', 4435: 'NOTE_CS8', 4699: 'NOTE_D8', 4978: 'NOTE_DS8'
}

def note_to_frequency(note):
    """Convert MIDI note number to frequency in Hz"""
    return 440.0 * (2.0 ** ((note - 69) / 12.0))

def frequency_to_note_name(freq):
    """Convert frequency to closest note name constant"""
    closest_freq = min(NOTE_NAMES.keys(), key=lambda x: abs(x - freq))
    return NOTE_NAMES[closest_freq]

def midi_to_beeper_tones(midi_file_path, output_file):
    """Convert MIDI file to beeper tones array for Arduino/ESP32"""
    
    mid = MidiFile(midi_file_path)
    
    # Get tempo (microseconds per beat)
    tempo = 500000  # Default 120 BPM
    ticks_per_beat = mid.ticks_per_beat
    
    # Find tempo from MIDI file
    for track in mid.tracks:
        for msg in track:
            if msg.type == 'set_tempo':
                tempo = msg.tempo
                break
    
    # Calculate BPM
    bpm = int(60000000 / tempo)
    
    # Calculate time per tick in milliseconds
    ms_per_tick = (tempo / 1000) / ticks_per_beat
    
    # Parse notes - only use first track with notes
    notes = []
    
    for track in mid.tracks:
        track_notes = []
        current_time = 0
        active_notes = {}
        
        for msg in track:
            current_time += msg.time
            
            if msg.type == 'note_on' and msg.velocity > 0:
                active_notes[msg.note] = current_time
            elif (msg.type == 'note_off') or (msg.type == 'note_on' and msg.velocity == 0):
                if msg.note in active_notes:
                    start_time = active_notes[msg.note]
                    duration = current_time - start_time
                    frequency = note_to_frequency(msg.note)
                    duration_ms = int(duration * ms_per_tick)
                    
                    if duration_ms > 0:
                        track_notes.append({
                            'time': int(start_time * ms_per_tick),
                            'frequency': int(frequency),
                            'duration': duration_ms,
                            'note': msg.note
                        })
                    del active_notes[msg.note]
        
        if track_notes:
            notes = track_notes
            break
    
    # Sort by time
    notes.sort(key=lambda x: x['time'])
    
    # Calculate note duration based on tempo (whole note = 4 beats)
    whole_note_duration = (60000 * 4) / bpm
    
    # Convert durations to note values (4=quarter, 8=eighth, etc.)
    melody_array = []
    for note in notes:
        freq = note['frequency']
        note_name = frequency_to_note_name(freq)
        duration_ms = note['duration']
        
        # Find closest note division
        note_value = int(round(whole_note_duration / duration_ms))
        if note_value < 1:
            note_value = 1
        elif note_value > 32:
            note_value = 32
            
        melody_array.append((note_name, note_value))
    
    # Write Arduino code
    with open(output_file, 'w') as f:
        # Write header with note definitions
        f.write("/*\n")
        f.write("  Blink-182 - All The Small Things\n")
        f.write("  Connect a piezo buzzer or speaker to pin 23 or select a new pin.\n")
        f.write("  \n")
        f.write("  Converted from MIDI file\n")
        f.write("*/\n\n")
        
        # Write all note definitions
        for freq in sorted(NOTE_NAMES.keys()):
            f.write(f"#define {NOTE_NAMES[freq]}  {freq}\n")
        f.write("#define REST      0\n\n")
        
        f.write(f"// change this to make the song slower or faster\n")
        f.write(f"int tempo = {bpm};\n\n")
        
        f.write("// notes of the melody followed by the duration.\n")
        f.write("// a 4 means a quarter note, 8 an eighth, 16 sixteenth, so on\n")
        f.write("// negative numbers are used to represent dotted notes\n")
        f.write("int melody[] = {\n")
        
        # Limit to reasonable number of notes
        max_notes = 500
        for i, (note_name, duration) in enumerate(melody_array[:max_notes]):
            if i > 0 and i % 8 == 0:
                f.write("\n")
            f.write(f"  {note_name}, {duration},")
        
        f.write("\n};\n\n")
        
        # Write setup and loop functions
        f.write("// sizeof gives the number of bytes, each int value is composed of two bytes (16 bits)\n")
        f.write("// there are two values per note (pitch and duration), so for each note there are four bytes\n")
        f.write("int notes = sizeof(melody) / sizeof(melody[0]) / 2;\n\n")
        f.write("// this calculates the duration of a whole note in ms\n")
        f.write("int wholenote = (60000 * 4) / tempo;\n\n")
        f.write("int divider = 0, noteDuration = 0;\n\n")
        f.write("void setup() {\n")
        f.write("  // iterate over the notes of the melody:\n")
        f.write("  // Remember, the array is twice the number of notes (notes + durations)\n")
        f.write("  for (int thisNote = 0; thisNote < notes * 2; thisNote = thisNote + 2) {\n\n")
        f.write("    // calculates the duration of each note\n")
        f.write("    divider = melody[thisNote + 1];\n")
        f.write("    if (divider > 0) {\n")
        f.write("      // regular note, just proceed\n")
        f.write("      noteDuration = (wholenote) / divider;\n")
        f.write("    } else if (divider < 0) {\n")
        f.write("      // dotted notes are represented with negative durations!!\n")
        f.write("      noteDuration = (wholenote) / abs(divider);\n")
        f.write("      noteDuration *= 1.5; // increases the duration in half for dotted notes\n")
        f.write("    }\n\n")
        f.write("    // we only play the note for 90% of the duration, leaving 10% as a pause\n")
        f.write("    tone(23, melody[thisNote], noteDuration * 0.9);\n\n")
        f.write("    // Wait for the specief duration before playing the next note.\n")
        f.write("    delay(noteDuration);\n\n")
        f.write("    // stop the waveform generation before the next note.\n")
        f.write("    noTone(23);\n")
        f.write("  }\n")
        f.write("}\n\n")
        f.write("void loop() {\n")
        f.write("  // no need to repeat the melody.\n")
        f.write("}\n")
    
    return len(melody_array)

if __name__ == "__main__":
    import os
    import glob
    
    # Find all MIDI files in assets folder
    midi_files = glob.glob("assets/*.mid") + glob.glob("assets/*.midi")
    
    if not midi_files:
        print("No MIDI files found in assets folder")
    else:
        for midi_file in midi_files:
            # Get the base filename without extension
            base_name = os.path.splitext(os.path.basename(midi_file))[0]
            # Create output .ino file in src folder
            output_file = f"src/{base_name}.ino"
            
            num_notes = midi_to_beeper_tones(midi_file, output_file)
            print(f"Converted {num_notes} notes from {midi_file}")
            print(f"Output written to {output_file}")
            print()
