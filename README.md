# Stream Idea
Create a clone of [Infinite Craft](https://neal.fun/infinite-craft/) using Gemini and DigitalOcean's Gradient AI that focuses on combining programming and technology terms to make other programming terms!

## Environment Variables

Required:
- `DO_POSTGRES_URL`: Postgres connection string used for persistent combination caching.
- `DO_AGENT_KEY`: API token for DigitalOcean agent calls.
- `DO_AGENT_URL`: Base URL for DigitalOcean agent calls.

The API now stores combination results in Postgres, so cache survives app restarts.
Combination keys are order-normalized, which means `A + B` and `B + A` map to the same cached row.
If Postgres is unavailable or `DO_POSTGRES_URL` is missing, the API fails at startup.

# Key Points for Our Version of Infinite Craft!
- [ ] Starting with 6 Base Elements
    - int
    - float
    - double
    - char
    - bool
    - void
- [x] Has a cool theme to it (maybe coding related!)
- [x] Combine two things into one new thing 
- [ ] Cache pre-combined items for faster fetching
- [x] Use GenAI for building unknown combinations
- [ ] Maybe provide a document link for newly combined things

# Steps and Plans
- [ ] Build out a back end that's capable of caching combos and calling GenAI for new combos
    - [x] Use FastAPI to quickly make the API
    - [x] For GenAI, take different approaches
        - [x] Google Gemini
            - [x] Use structured outputs to make our lives easier
        - [x] DigitalOcean's Gradient AI Agents
    - [x] API endpoint can specify an engine
    - [x] Use Postgres for caching pre-calculated results
- [ ] Build out a nice snappy front end that lets you drag elements together to create new elements
    - [ ] Identify libraries to move around objects
    - [ ] Link connection of two objects to a POST request
- [ ] Host it on DigitalOcean so that all y'all can play it!