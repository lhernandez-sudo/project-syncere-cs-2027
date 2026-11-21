# Snack City Royale

A three-minute, automatic battle-royale icebreaker for the four snack teams:
**Cheesy, Juicy, Crispy, and Spicy**. Hand out the same team tickets as the
Derby, project the city, and cheer for the last snack standing.

## Run

From the repository root:

```powershell
python activities/snack-city-royale/snack_city_royale.py
```

Or open this folder and run `python snack_city_royale.py`. On Windows you can
use `py -3` instead of `python`. Only this one Python file is needed. It uses
the standard library and opens a self-contained HTML show in your browser.
No installation, server, internet connection, or student devices are needed.

## The show

- Neon city streets with moving traffic, food businesses, and palm trees.
- Original cartoon cars and food-themed weapons for each snack.
- Eight automatic encounters, police chases, loot drops, wanted stars, and
  a shrinking sauce-storm circle.
- Three permanent knockouts at 1:20, 2:05, and 2:46. Wrecked cars remain visible.
- A winner celebration during the final 14 seconds of the three-minute show.
- Each team has an equal 25% chance of winning. A fresh show draws a new result.

This is an automatic spectator show, with a randomized champion and scripted
chases and knockouts. Students cheer for their tickets rather than controlling
the cars. All visuals, food attacks, and synthesized music are original.

## Host controls

1. Print the 18 black-and-white tickets and hand one to each student. The teams
   have 5, 5, 4, and 4 tickets. Existing Derby team assignments also work.
2. Press **F** for fullscreen.
3. Optionally click **Choose music file** and select local audio you have
   permission to use. The file stays in your browser and loops for the show.
4. Click **LET THE NONSENSE BEGIN**. This enables audio and starts the timer.

**Space** pauses the entire show. **M** toggles music and effects.
After the finale, **New race** returns to the lobby for another random show.
Choose your local audio again after reopening the HTML file.

To export the standalone HTML without opening a browser:

```powershell
python snack_city_royale.py --output snack_city.html --no-browser
```

The earlier [Snackdown Derby](../snackdown-derby/README.md) remains available
separately. This activity is also separate from the PiCar-X lesson.
