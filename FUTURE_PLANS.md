# JARVIS: Next Steps / Stuff to Fix

Basically priorities are getting the env stable and then actually making it do more (recsys, dashboard, ...)

## 1. Deployment & Infra (The "make it run anywhere" bucket)
- [ ] **Dockerize it all:** The base `Dockerfile` is there, but it’s probably going to break the moment it tries to touch the mic or a GPU. 
    - *Task:* Fix volume mapping for local LLM sockets and figure out the `--device` flags for audio passthrough so it doesn't die on startup
- [ ] **Compose file:** Get `docker-compose.yml` working, spin up the DB and Ollama automatically if they aren't already running

## 2. New Skills 
- [ ] **Media/Movie Adapter:** - *Idea:* Let it recommend movies so I stop scrolling for an hour. 
    - *Execution:* Hook into TMDB API or just scrape a local vector store. Need to update the router logic so it doesn't try to "consult" on a movie like it's a CPU.
- [ ] **Visuals for PC Stats:** - *Problem:* Text summaries are getting old. 
    - *Task:* Swap `print()` for `rich` or just spin up a quick dashboard

## 3. Reliability (aka Testing)
- [ ] **Stop "Testing in Prod":** Need actual coverage for `assistant_app`. 
    - *Focus:* Mock the heavy stuff (TTS/STT/LLM) 
    - *Coverage:* Specifically the routing logic and the DB ingestion scripts. If the router breaks, the whole thing is useless.

---