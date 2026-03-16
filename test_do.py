import dotenv
import requests
import os

dotenv.load_dotenv()

DO_AGENT_KEY = os.environ.get("DO_AGENT_KEY")
DO_AGENT_URL = os.environ.get("DO_AGENT_URL")
if __name__ == "__main__":
    response = requests.post(DO_AGENT_URL + "/api/v1/chat/completions", 
                            headers={
                                "Authorization": f"Bearer {DO_AGENT_KEY}",
                                "Content-Type": "application/json"
                            },
                            json = {
                                "messages" : [
                                    {
                                        "role": "user",
                                        "content": "{\"first\": \"Python\", \"second\": \"JavaScript\"}"
                                    }
                                ]
                            })
    print(response.status_code)
    print(response.json())
    result = response.json()['choices'][0]['message']['content']
    print(result)