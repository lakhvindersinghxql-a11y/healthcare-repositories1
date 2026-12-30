HEALTHCARE OPERATIONS DASHBOARD
Modules: patient journey, appointment gaps, logistics fleet, delivery route optimiser,
supply chain, bill of materials. All data is synthetic sample data.

FILES
app.py          Dashboard code
healthcare.sql  Tables and sample data (SQLite, loaded automatically by app.py)
README.txt      This file

SETUP (once)
1. Put all three files in one folder and open that folder in VS Code.
2. Install the "Python" and "Jupyter" extensions.
3. In the terminal:  pip install pandas matplotlib ipywidgets ipykernel

RUN
1. Open app.py and click "Run Cell" above the first line (not the normal Run Python File button).
2. The dashboard opens in the Interactive window inside VS Code.
3. To place it below the code, drag the "Interactive" tab to the bottom half of the editor.

USE
Pick a module, then click Analyse or Optimise. "Show all charts" displays everything.

ASSUMPTIONS (change in app.py)
Journey what-if: bottleneck time cut by 30%.
Gaps: 80% of open slots filled, 50% of no-shows recovered.
Safety stock: 3 days. Distances are straight-line km from the depot.
The route method is a good heuristic, not a guaranteed best answer.
