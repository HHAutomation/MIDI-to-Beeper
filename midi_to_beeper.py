import mido
from mido import MidiFile

def note_to_frequency(note):
    """Convert MIDI note number to frequency in Hz"""
    return 440.0 * (2.0 ** ((note - 69) / 12.0))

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
    
    # Calculate time per tick in milliseconds
    ms_per_tick = (tempo / 1000) / ticks_per_beat
    
    # Parse notes
    notes = []
    current_time = 0
    active_notes = {}
    
    for track in mid.tracks:
        current_time = 0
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
                        notes.append({
                            'time': int(start_time * ms_per_tick),
                            'frequency': int(frequency),
                            'duration': duration_ms,
                            'note': msg.note
                        })
                    del active_notes[msg.note]
    
    # Sort by time
    notes.sort(key=lambda x: x['time'])
    
    # Generate Arduino/ESP32 code
    with open(output_file, 'w') as f:
        f.write("// Generated beeper tones from MIDI file\n")
        f.write("// Format: {frequency (Hz), duration (ms)}\n\n")
        f.write("const int BUZZER_PIN = 23; // Change to your buzzer pin\n\n")
        f.write("struct Tone {\n")
        f.write("  int frequency;\n")
        f.write("  int duration;\n")
        f.write("};\n\n")
        f.write(f"const int NUM_TONES = {len(notes)};\n\n")
        f.write("const Tone melody[] = {\n")
        
        # Limit output to prevent too large arrays
        max_notes = 500
        for i, note in enumerate(notes[:max_notes]):
            f.write(f"  {{{note['frequency']}, {note['duration']}}}")
            if i < len(notes[:max_notes]) - 1:
                f.write(",")
            f.write(f"  // Note {note['note']}\n")
        
        f.write("};\n\n")
        
        f.write("void setup() {\n")
        f.write("  pinMode(BUZZER_PIN, OUTPUT);\n")
        f.write("}\n\n")
        
        f.write("void loop() {\n")
        f.write("  for (int i = 0; i < NUM_TONES; i++) {\n")
        f.write("    if (melody[i].frequency > 0) {\n")
        f.write("      tone(BUZZER_PIN, melody[i].frequency, melody[i].duration);\n")
        f.write("    }\n")
        f.write("    delay(melody[i].duration);\n")
        f.write("    noTone(BUZZER_PIN);\n")
        f.write("  }\n")
        f.write("  delay(2000); // Pause before repeating\n")
        f.write("}\n")
    
    return len(notes)

if __name__ == "__main__":
    midi_file = "assets/Blink_182_-_All_the_Small_Things.mid"
    output_file = "src/main.cpp"
    
    num_notes = midi_to_beeper_tones(midi_file, output_file)
    print(f"Converted {num_notes} notes from MIDI file")
    print(f"Output written to {output_file}")
