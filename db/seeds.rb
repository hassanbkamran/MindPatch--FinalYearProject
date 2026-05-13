# MindPatch Seeds – Micro-recovery interventions library
# Run: bundle exec rails db:seed

INTERVENTIONS = [
  # ── Breathing ───────────────────────────────────────────────────────────
  {
    title: "4-7-8 Box Breathing",
    category: "breathing",
    description: "Inhale for 4 seconds, hold for 7, exhale for 8. " \
                 "Repeat 3 times. This activates the parasympathetic nervous system, " \
                 "reducing cortisol and restoring mental clarity.",
    duration_seconds: 45,
    active: true,
  },
  {
    title: "Physiological Sigh",
    category: "breathing",
    description: "Take a deep breath in, then a second short inhale on top. " \
                 "Exhale fully and slowly through the mouth. " \
                 "Research shows a single double-inhale sighs deflates overinflated alveoli " \
                 "and rapidly reduces stress within seconds.",
    duration_seconds: 20,
    active: true,
  },
  {
    title: "Diaphragmatic Breathing",
    category: "breathing",
    description: "Place one hand on your belly. Breathe in slowly through your nose, " \
                 "letting your belly push your hand out. Breathe out through pursed lips. " \
                 "Focus entirely on the movement for 30 seconds.",
    duration_seconds: 30,
    active: true,
  },

  # ── Posture ─────────────────────────────────────────────────────────────
  {
    title: "Neck & Shoulder Reset",
    category: "posture",
    description: "Slowly roll your shoulders back 5 times. Gently tilt your head " \
                 "left and right, holding each side for 5 seconds. Finish with a chin tuck. " \
                 "Relieves tension from screen work.",
    duration_seconds: 40,
    active: true,
  },
  {
    title: "Power Posture Check",
    category: "posture",
    description: "Sit back fully in your chair. Uncross your legs, feet flat on the floor. " \
                 "Roll shoulders back and down. Raise your chin slightly. " \
                 "Hold for 20 seconds while taking slow breaths.",
    duration_seconds: 25,
    active: true,
  },
  {
    title: "Wrist & Hand Stretch",
    category: "posture",
    description: "Extend both arms in front of you. Flex fingers up for 5 seconds, " \
                 "then down for 5 seconds. Rotate wrists in circles both directions. " \
                 "Reduces risk of repetitive strain injury.",
    duration_seconds: 30,
    active: true,
  },

  # ── Meditation ──────────────────────────────────────────────────────────
  {
    title: "Micro Mindfulness Scan",
    category: "meditation",
    description: "Close your eyes. Quickly scan from your head downward — notice any " \
                 "areas of tension without judgment. Breathe into them. " \
                 "This 30-second body scan resets attentional resources.",
    duration_seconds: 30,
    active: true,
  },
  {
    title: "Single-Breath Focus Reset",
    category: "meditation",
    description: "Stop all activity. Take one very slow, deliberate breath in and out. " \
                 "As you exhale, consciously release the current task from your mind. " \
                 "Observe the brief pause before your next thought. Done.",
    duration_seconds: 20,
    active: true,
  },

  # ── Focus Music ─────────────────────────────────────────────────────────
  {
    title: "Brown Noise Micro-Dose",
    category: "focus_music",
    description: "Put on headphones and play brown noise or lo-fi beats for 60 seconds. " \
                 "Close your eyes or look at a distant point. " \
                 "Research shows non-lyrical audio masks cognitive interruptions effectively.",
    duration_seconds: 60,
    active: true,
  },
  {
    title: "Nature Sound Break",
    category: "focus_music",
    description: "Listen to 45 seconds of rain, forest, or ocean sounds. " \
                 "Attentional Restoration Theory shows natural soundscapes " \
                 "replenish directed-attention fatigue significantly faster than silence.",
    duration_seconds: 45,
    active: true,
  },

  # ── Mindfulness ─────────────────────────────────────────────────────────
  {
    title: "5-4-3-2-1 Grounding",
    category: "mindfulness",
    description: "Acknowledge 5 things you can see, 4 you can touch, 3 you can hear, " \
                 "2 you can smell, 1 you can taste. This grounding exercise redirects " \
                 "attention away from cognitive loops and reduces acute overload.",
    duration_seconds: 60,
    active: true,
  },
  {
    title: "20-20-20 Eye Reset",
    category: "mindfulness",
    description: "Every 20 minutes of screen work: look at something 20 feet away " \
                 "for 20 seconds. Blink rapidly 10 times to re-moisturise. " \
                 "Reduces digital eye strain which compounds cognitive fatigue.",
    duration_seconds: 25,
    active: true,
  },
].freeze

puts "Seeding interventions..."
INTERVENTIONS.each do |attrs|
  Intervention.find_or_create_by!(title: attrs[:title]) do |i|
    i.assign_attributes(attrs)
  end
end
puts "✓ #{Intervention.count} interventions seeded."