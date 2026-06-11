# Pac-Man (Pygame)

Kooliprojekt, mis ühendab kahe näidisprojekti ideed:

- `shivammathur/pacman`: lihtne Pygame'i mängutsükkel, seinad, punktid ja kokkupõrked.
- `kushagra219/Pacman-Pygame`: ruudustikul liikumine, BFS-teekonnaotsing, elud ja jõupelletid.

Projekt kasutab eraldi kirjutatud koodi ning kaasasolevaid pildi- ja helifaile.

## Käivitamine

1. Paigalda Python 3.10 või uuem.
2. Ava terminal selles kaustas.
3. Paigalda Pygame:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Käivita mäng:

   ```powershell
   python main.py
   ```

Windowsis saab kasutada ka faili `kaivita.bat`.

## Juhtimine

- Nooleklahvid või `WASD`: liikumine
- `P`: paus
- `M`: heli sisse/välja
- `Enter` või `Space`: mängu alustamine ja uus mäng
- `Esc`: väljumine

## Mängu eesmärk

Söö kõik väikesed täpid. Suur jõupellet muudab kummitused ajutiselt siniseks ja siis saab Pac-Man neid süüa. Kokkupõrge tavalise kummitusega võtab ühe elu.

## Viited

- https://github.com/shivammathur/pacman
- https://github.com/kushagra219/Pacman-Pygame
