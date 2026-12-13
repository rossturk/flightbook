# Serve the site locally (index.html fetches its JSON, so file:// won't work)
run port="8000":
    @echo "flightbook → http://localhost:{{port}}/"
    @(sleep 1 && open "http://localhost:{{port}}/") &
    python3 -m http.server {{port}}
