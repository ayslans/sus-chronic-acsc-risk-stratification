# IEEE Signal Processing Society Conference Paper Guidelines

Instructions for writing a LaTeX paper with the IEEE SPS conference template (`ieeeconf.cls` v1.1), used by ICASSP, ICIP and SPS workshops.

## Language
All manuscripts must be in English.

## Review mode and anonymity
The template is set to `\documentclass[10pt,doubleanonymous]{ieeeconf}`, which hides authors and adds line numbers.

* Do not include information that identifies the authors (acknowledgments, grant IDs, non-anonymous links).
* Cite your own previous work in the third person.
* Do not add an acknowledgments section in the review version.

## Paper length
Up to 4 pages of technical content (text, figures, tables, equations). One additional (5th) page may contain only references.
Overlength papers are rejected. Be concise: this is a short conference paper, not a journal article.

## Formatting
* Do not modify page geometry, margins, column widths, font sizes or spacing; they are enforced by the class.
* Do not use `\vspace` or other space-altering commands.
* Two-column format, US-letter paper. Do not paginate.
* Major headings: lower case except the first word. Avoid sub-subheadings; never use a single subsection inside a section.
* Use footnotes sparingly or not at all.

## Figures
* Captions go **below** figures. Number and caption every figure.
* Prefer `[t]` placement. Figures may span both columns with `figure*`.
* Use `\includegraphics[width=\columnwidth]{figures/...}`.
* Figures must be readable in black and white: use markers and line styles, not color alone.

```latex
\begin{figure}[t]
  \centering
  \centerline{\includegraphics[width=\columnwidth]{figures/figure_1.png}}
  \caption{Example caption.}
  \label{fig:results}
\end{figure}
```

## Tables
* Captions go **above** tables. Use `booktabs` (`\toprule`, `\midrule`, `\bottomrule`), no vertical lines.
* `siunitx` is available for aligning numbers.

```latex
\begin{table}[t]
\centering
\caption{Results.}
\label{tab:results}
\begin{tabular}{lcc}
  \toprule
  Method & Metric A & Metric B \\
  \midrule
  Baseline & 0.63 & 0.72 \\
  Proposed & \textbf{0.68} & \textbf{0.75} \\
  \bottomrule
\end{tabular}
\end{table}
```

## Equations
Number displayed equations and define every symbol right before or after the equation. Reference with `\cref{eq:...}`, and `\Cref{...}` at the start of a sentence.

## Cross-references
Use `\cref{...}` for figures, tables, equations and sections.

## References
Numbered in order of appearance, cited in square brackets with `\cite{...}`. Style: `IEEEtran.bst`, file `references.bib`.

## Important Rules
* Keep the existing packages in the template unchanged. Do not add `hyperref` (the class already loads it).
* All figures reside in the `figures` directory. Always include the `figures/` prefix in `\includegraphics`.
* Always use this author placeholder: Ambitious AI Researcher, AI Research Institute, 123 AI Avenue, ML City.
