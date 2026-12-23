# Repository instructions

## Project shape

This repository is currently a small RO-engineering project with no application source yet. `README.md` contains only the project name. The domain workflows are recorded in `.github/skills/roenginskill/SKILL.md`; web implementation and UI conventions are in `.github/skills/webdevdesigner/SKILL.md`. Read the applicable skill when a task involves those areas rather than duplicating its detailed guidance here.

## Build, test, and lint

There are no build, test, or lint commands or test framework defined in the current repository. Check the project manifests and tooling when application code is added; do not assume a framework or invent commands.

## Reverse-osmosis engineering

- Use SI units and explicit pressure basis (`barg` or `bara`); include units in engineering variable names such as `feed_flow_m3h` and `pressure_bar`.
- Do not invent feed analyses, membrane characteristics, or pump curves. List missing inputs and clearly label any assumptions.
- For calculations, show the equation, inputs, result, and units. Treat screening limits as preliminary; verify final designs against current manufacturer limits and projection software.
- Keep input data, physical equations, and reporting separate. Validate physical inputs (including recovery, flows, and NDP); for design-level projections, iterate to convergence and calculate element by element.
- Verify water and salt mass balances. Present design outputs with assumptions, results, limit checks, and open risks.

## Web application work

For web tasks, follow the existing framework if one has been introduced; the repository does not currently establish a web stack. Keep routes thin, place business logic in services and data access in models or repositories, validate input server-side, and keep configuration in environment variables. Follow the detailed accessibility, UX, security, and responsive-design guidance in `.github/skills/webdevdesigner/SKILL.md`.
