# Stream Idea
Create a clone of [Infinite Craft](https://neal.fun/infinite-craft/) using Gemini and DigitalOcean's Gradient AI that focuses on combining programming and technology terms to make other programming terms!

## Environment Variables

Required:
- `DO_POSTGRES_URL`: Postgres connection string used for persistent combination caching.
- `DO_AGENT_KEY`: API token for DigitalOcean agent calls.
- `DO_AGENT_URL`: Base URL for DigitalOcean agent calls.

The API now stores items and recipes in Postgres, so generated combinations survive app restarts.
The `objects` table stores canonical items, and the `combinations` table stores normalized recipes.
Combination recipes are order-normalized, which means `A + B` and `B + A` map to the same stored recipe.
The six base objects are seeded automatically at startup: `int`, `float`, `double`, `char`, `bool`, and `void`.
By default, `/api/combine` only accepts input names that already exist in the `objects` table and returns HTTP 400 for unknown inputs.
Use `allow_unknown_inputs=true` only for testing when you want the API to create missing input objects before generation.
If Postgres is unavailable or `DO_POSTGRES_URL` is missing, the API fails at startup.

## API Notes

- `GET /api/combine`: Combines two existing objects and caches the recipe in Postgres.
- `GET /api/objects`: Returns all known objects in the database.
- `GET /api/objects/{object_name}/recipes`: Returns every known recipe where the object appears as an input or as the result.
- `POST /api/reset`: Clears all stored recipes and objects, then reseeds the six initial base objects.

# Key Points for Our Version of Infinite Craft!
- [x] Starting with 6 Base Elements
    - [x] int
    - [x] float
    - [x] double
    - [x] char
    - [x] bool
    - [x] void
- [x] Has a cool theme to it (maybe coding related!)
- [x] Combine two things into one new thing 
- [x] Cache pre-combined items for faster fetching
- [x] Use GenAI for building unknown combinations
- [ ] Maybe provide a document link for newly combined things

# Steps and Plans
- [x] Build out a back end that's capable of caching combos and calling GenAI for new combos
    - [x] Use FastAPI to quickly make the API
    - [x] For GenAI, take different approaches
        - [x] Google Gemini
            - [x] Use structured outputs to make our lives easier
        - [x] DigitalOcean's Gradient AI Agents
    - [x] API endpoint can specify an engine
    - [x] Use Postgres objects and combinations tables for persistent recipes
- [x] Build out a nice snappy front end that lets you drag elements together to create new elements
    - [x] Identify libraries to move around objects
    - [x] Link connection of two objects to a POST request
- [ ] Host it on DigitalOcean so that all y'all can play it!


# Updates
- [x] When clicking items in the word bank, add them to the canvas so I don't have to drag them
- [x] While waiting for the API, the two words that are to be combined should indicate they're combining. Maybe change their color to show loading
- [x] Fix issue with LLM providing emojis in the word
- [x] Add emojis to the little objects on the front end
- [x] If object already exists after a combination, do not add a new entry, instead pull the emoji and object from the previous entry to avoid duplicates.
- [x] Order word bank by time created, not alphabetically
- [x] Make the word bank a scrollable section so that the page doesn't expand forever