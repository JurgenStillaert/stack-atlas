# Stack Atlas PyTorch-test

De testsite biedt één oefening in de Stack Atlas-browsereditor. **Run** en **Check** sturen de code rechtstreeks naar `127.0.0.1:54897` op de computer van de cursist. Die Python-runner gebruikt PyTorch op de CPU. De editor bewaart het concept in de browser. De website draait als een statische Nginx-container en heeft geen database of uitvoer-API.

## De oefening openen

Open [Stack Atlas](https://stackatlas.codefondo.eu), download de runner en pak de ZIP uit. Start Docker Desktop met Linux-containers of gebruik Docker Engine met Compose. Open een terminal in de uitgepakte map en voer uit:

```sh
docker compose up --build -d --wait
docker compose logs runner
```

De eerste build downloadt PyTorch. Plak de laatste `Pairing code` in de editor en kies **Run** of **Check**. Geef de site toegang tot localhost als de browser daarom vraagt. De code wijzigt bij elke start van de runner. Stop hem na de oefening met `docker compose stop`.

## De testsite bouwen

```sh
docker build --file preview/Dockerfile --tag stack-atlas-pytorch-preview .
docker run --rm --publish 127.0.0.1:54895:8080 stack-atlas-pytorch-preview
```

Open voor lokale ontwikkeling `http://127.0.0.1:54895`. Gebruik bij het starten van de runner `STACK_ATLAS_PREVIEW_ORIGIN=http://127.0.0.1:54895` als omgevingsvariabele in je shell of in een lokaal `.env`-bestand naast `compose.yaml`. De standaardinstelling accepteert alleen de HTTPS-herkomst van de Codefondo-testsite.
