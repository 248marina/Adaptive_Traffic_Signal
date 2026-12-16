# Presentation

`Adaptive_Traffic_Signal_Presentation.pptx` - the editable deck (16:9).

Both the PPTX and its PDF export are in this folder, so the deck travels with the repository.

Structure (15 slides, results-led: the measured table and the honest-reading slide are the visual centre): title, the problem, objectives, the 4x4 environment, the multi-agent formulation
(state/action/reward), Q-learning, PPO, the baselines, the evaluation protocol, the results,
what the XAI shows, the demo, the limitations, and the role split.

The deck is built on the ten-seed evaluation, the same numbers as the report and the dashboard. The
chart on slide 10 (the honest reading) is generated from
`comparison_analysis/outputs/significance.csv`, and the results table on slide 9 from
`comparison_analysis/outputs/comparison_by_method.csv`.

The deck uses the same visual identity as the viewer: dark navy background, signal green / amber /
red accents, and the grid motif. Figures are the real ones from `qlearning_agent/outputs/`,
`ppo_agent/outputs/`, `comparison_analysis/outputs/` and `demo/`.

To export a PDF: open the deck in PowerPoint / LibreOffice and export, or
`libreoffice --headless --convert-to pdf Adaptive_Traffic_Signal_Presentation.pptx`.
