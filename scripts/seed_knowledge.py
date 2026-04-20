#!/usr/bin/env python3
"""seed_knowledge.py — Populate the Qdrant knowledge collection with Ableton effect documentation.

This script seeds ~30 knowledge documents covering the most important Ableton
Live 12 audio and MIDI effects. Run it once before using the /ask endpoint.

Usage:
    python scripts/seed_knowledge.py
    python scripts/seed_knowledge.py --knowledge-api-url http://localhost:8001
"""

import argparse
import sys
import urllib.request
import urllib.error
import json

KNOWLEDGE_DOCUMENTS = [
    # --- EQ / Filtering ---
    {
        "statement": (
            "EQ Eight is Ableton's parametric equaliser with 8 adjustable frequency bands. "
            "Each band can be set to a bell, shelf, or filter shape. "
            "To darken or dampen a sound, reduce the high-shelf band (above 8kHz) and lower the upper-mid band (2–5kHz). "
            "Setting the high-shelf gain to -6dB or lower significantly reduces brightness. "
            "Setting all mid and high frequencies to 0 (minimum gain) will greatly dampen the overall sound. "
            "EQ Eight has a 'Spectrum' display that shows the frequency content of the signal in real time."
        )
    },
    {
        "statement": (
            "EQ Three is a simpler 3-band equaliser in Ableton with separate Low, Mid, and High controls. "
            "Each band has a gain knob and a kill switch (mutes that frequency range entirely). "
            "Useful for quick tone shaping during a live performance or for filtering a single element in a mix."
        )
    },
    {
        "statement": (
            "Auto Filter is Ableton's classic filter effect. "
            "It supports Low-Pass, High-Pass, Band-Pass, Notch, and Formant filter shapes. "
            "To darken a sound, use a Low-Pass filter and reduce the Frequency cutoff — lower values (e.g. 500Hz–2kHz) remove more high-frequency content. "
            "The Resonance (Q) knob adds a peak at the cutoff frequency; high values create a more pronounced filter sweep. "
            "The LFO and Envelope sections can modulate the cutoff over time for movement."
        )
    },

    # --- Dynamics ---
    {
        "statement": (
            "Compressor in Ableton reduces the dynamic range of a signal. "
            "Threshold sets the level above which compression begins. "
            "Ratio determines how much the signal is compressed (e.g. 4:1 means every 4dB above the threshold becomes 1dB). "
            "Attack controls how quickly compression kicks in; a slower attack lets transients through. "
            "Release controls how quickly compression stops after the signal drops below the threshold. "
            "Make-up Gain compensates for the volume reduction caused by compression."
        )
    },
    {
        "statement": (
            "Multiband Dynamics in Ableton splits the signal into three frequency bands (Low, Mid, High) and applies independent compression or expansion to each. "
            "Use it to compress only the low end of a bass without affecting the high-frequency click, or to control harshness in the mids. "
            "The 'Amount' knob at the bottom blends between dry and processed signal."
        )
    },
    {
        "statement": (
            "Limiter in Ableton prevents a signal from exceeding 0dBFS (the maximum digital level). "
            "It is essentially a compressor with an infinite ratio. "
            "Place a Limiter at the end of your master chain to prevent clipping. "
            "The Ceiling control sets the maximum output level; -1dBFS is a common setting to leave headroom for streaming platforms."
        )
    },
    {
        "statement": (
            "Gate in Ableton silences a signal when it falls below a set Threshold. "
            "Use it to remove background noise or bleed between hits on a drum track. "
            "Attack and Release control how quickly the gate opens and closes. "
            "A slow Release avoids abrupt cutoffs that sound unnatural."
        )
    },

    # --- Saturation / Distortion ---
    {
        "statement": (
            "Saturator in Ableton adds harmonic saturation and warmth. "
            "The Drive control determines the amount of saturation applied. "
            "The Waveshaper section offers different saturation curves (Soft Clip, Hard Clip, Sine, etc.). "
            "Soft Clip adds subtle warmth similar to tape; Hard Clip adds aggressive digital distortion. "
            "Use Saturator on bass to add harmonic content that makes it audible on small speakers."
        )
    },
    {
        "statement": (
            "Overdrive in Ableton simulates guitar amplifier distortion. "
            "Drive increases the amount of distortion. "
            "Tone controls the brightness of the distortion. "
            "Use on synths, drums, or guitars to add grit and character."
        )
    },
    {
        "statement": (
            "Redux in Ableton reduces bit depth and sample rate (bit crushing). "
            "Bit Depth control: lower values (e.g. 4-bit) create heavy lo-fi degradation. "
            "Sample Rate control: lower values create aliasing artefacts and a crunchy texture. "
            "Use Redux subtly (e.g. 12-bit, full sample rate) for a vintage feel, or aggressively for lo-fi aesthetics."
        )
    },

    # --- Space / Ambience ---
    {
        "statement": (
            "Reverb in Ableton adds a sense of space by simulating room reflections. "
            "Decay Time controls how long the reverb tail lasts. "
            "Size sets the perceived size of the simulated room. "
            "Diffuse Network controls the density of early reflections. "
            "Use a short decay (under 1 second) for subtle room ambience; long decay (3+ seconds) for dramatic, washy effects. "
            "The Dry/Wet knob blends the original signal with the reverb; for send channels, set Dry/Wet to 100% wet."
        )
    },
    {
        "statement": (
            "Delay in Ableton creates echo repetitions of the signal. "
            "Delay Time sets the time between the original signal and its echo. "
            "Feedback controls how many repetitions occur (higher = more echos). "
            "L and R channel delays can be set independently for a stereo ping-pong effect. "
            "Filter knob applies a low-pass and high-pass filter to the feedback path, simulating tape echo degradation."
        )
    },
    {
        "statement": (
            "Echo in Ableton is a more complex delay with multiple modulation options. "
            "It includes a built-in Filter, Gate, Reverb, Wobble (wow and flutter), and Noise module. "
            "Use Echo for tape-style delays with character, not just clean echoes. "
            "The Sync button locks the delay time to the song's BPM for rhythmically locked echoes."
        )
    },

    # --- Modulation ---
    {
        "statement": (
            "Chorus-Ensemble in Ableton creates a lush, widened sound by combining slightly detuned copies of the signal. "
            "Voices sets the number of copies. "
            "Rate modulates the pitch of the copies over time. "
            "Use on pads and strings to add width and movement."
        )
    },
    {
        "statement": (
            "Phaser-Flanger in Ableton modulates phase relationships in the signal, creating a sweeping comb-filter effect. "
            "Phaser mode creates a swirling psychedelic effect; Flanger mode adds a jet-engine or metallic shimmer. "
            "Rate controls the speed of the modulation."
        )
    },

    # --- Utility / Analysis ---
    {
        "statement": (
            "Utility in Ableton is a simple gain and routing tool. "
            "Gain knob boosts or cuts the signal level. "
            "Stereo Width control: 0% is mono, 100% is normal stereo, over 100% widens the stereo field. "
            "L and R mute buttons silence individual channels. "
            "DC control removes DC offset (low-frequency hum at 0Hz). "
            "Use Utility before EQ or compression to ensure your signal is at the right level."
        )
    },
    {
        "statement": (
            "Spectrum in Ableton is a real-time frequency analyser. "
            "It shows the frequency content of the signal as a graph (dBFS on the Y axis, Hz on the X axis). "
            "Use it to identify problem frequencies before applying EQ. "
            "It is an analysis-only device — it does not modify the signal."
        )
    },

    # --- MIDI Effects ---
    {
        "statement": (
            "Arpeggiator is a MIDI effect in Ableton that automatically generates arpeggios from held chords. "
            "Style controls the direction: Up, Down, Up-Down, Random, etc. "
            "Rate sets the speed of the arpeggio, lockable to the song BPM. "
            "Steps can extend the arpeggio across multiple octaves."
        )
    },
    {
        "statement": (
            "Chord is a MIDI effect that adds extra notes to each incoming MIDI note, creating chords automatically. "
            "Up to 6 additional notes can be added at user-defined intervals in semitones. "
            "Use it to harmonise a simple melody without having to program chords manually."
        )
    },
    {
        "statement": (
            "Pitch is a MIDI effect that transposes incoming MIDI notes by a fixed number of semitones. "
            "Combined with the Chord effect it can create parallel harmonies. "
            "Note: Pitch shifts MIDI note values, not audio — use it before an instrument, not after."
        )
    },
    {
        "statement": (
            "Scale is a MIDI effect that maps incoming MIDI notes to a musical scale. "
            "Notes that fall outside the chosen scale are snapped to the nearest in-scale note. "
            "Useful for locking improvised melodies to a key, or for live performance safety nets."
        )
    },
    {
        "statement": (
            "Velocity is a MIDI effect that remaps incoming note velocities. "
            "The drive parameter controls compression-style velocity shaping. "
            "Out Low and Out High set the minimum and maximum output velocity range. "
            "Use it to make a performance sound more consistent or more expressive."
        )
    },
    {
        "statement": (
            "Random is a MIDI effect that adds random variations to pitch or velocity. "
            "Chance controls how often a note is affected. "
            "Amount controls the range of randomisation. "
            "Use it to humanise quantised MIDI sequences or add generative variation."
        )
    },

    # --- Practical production tips ---
    {
        "statement": (
            "To dampen or darken the sound of a sample in Ableton: "
            "1. Use EQ Eight — reduce the high-shelf (above 8kHz) and the upper-mid band (2–5kHz). "
            "   Setting highs and mediums to 0 (minimum gain) will significantly dampen the sound. "
            "2. Use Auto Filter with a Low-Pass filter shape — reduce the Frequency cutoff to remove high-frequency content. "
            "3. Use both EQ Eight and Auto Filter together for maximum control. "
            "4. Reduce the Gain on a Utility device to lower the overall level."
        )
    },
    {
        "statement": (
            "To add warmth and body to a thin sample: "
            "1. Use Saturator with a Soft Clip waveshaper and low Drive (10–20%) to add subtle harmonic richness. "
            "2. Use EQ Eight to boost around 200–400Hz (low-mids) for body. "
            "3. Use Compression with a moderate ratio (2:1 to 4:1) to even out the dynamics and make it feel fuller."
        )
    },
    {
        "statement": (
            "To make a sample sit further back in the mix (create depth): "
            "1. Add Reverb with a medium decay time (1–2 seconds) and increase the wet level. "
            "2. Use Auto Filter with a gentle Low-Pass to remove some high-frequency air. "
            "3. Add a small amount of pre-delay to the reverb (20–50ms) to separate the dry signal from the tail."
        )
    },
    {
        "statement": (
            "To make a sample sound more aggressive and upfront in the mix: "
            "1. Use Saturator or Overdrive to add harmonic distortion. "
            "2. Use EQ Eight to boost the presence range (3–5kHz) for attack and cut-through. "
            "3. Use a Compressor with a fast attack and short release to increase perceived loudness. "
            "4. Use Utility to slightly increase the gain."
        )
    },
]


def seed(api_url: str) -> None:
    print(f"Seeding {len(KNOWLEDGE_DOCUMENTS)} knowledge documents to {api_url}/teach ...")

    success = 0
    for i, doc in enumerate(KNOWLEDGE_DOCUMENTS, 1):
        payload = json.dumps({"statement": doc["statement"]}).encode()
        req = urllib.request.Request(
            f"{api_url}/teach",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read())
                if result.get("stored"):
                    success += 1
                    print(f"  [{i:02d}/{len(KNOWLEDGE_DOCUMENTS)}] OK")
                else:
                    print(f"  [{i:02d}/{len(KNOWLEDGE_DOCUMENTS)}] FAILED: {result.get('message')}")
        except urllib.error.URLError as e:
            print(f"  [{i:02d}/{len(KNOWLEDGE_DOCUMENTS)}] ERROR: {e}")
            print("  Is knowledge-api running? Try: docker compose up knowledge-api")
            sys.exit(1)

    print(f"\nSeeded {success}/{len(KNOWLEDGE_DOCUMENTS)} documents successfully.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the Ableton knowledge base")
    parser.add_argument(
        "--knowledge-api-url",
        default="http://localhost:8001",
        help="Base URL of the knowledge-api service (default: http://localhost:8001)",
    )
    args = parser.parse_args()
    seed(args.knowledge_api_url)


if __name__ == "__main__":
    main()
