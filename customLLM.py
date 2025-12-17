from vanna.base import VannaBase
from bytez import Bytez


class BytezLLM(VannaBase):
    def __init__(self,model_name, config=None):
        # super().__init__(config=config)
    # Implement here
# from bytez import Model

        key = "6d97683782bd7aea6e09491173edba51"
        sdk = Bytez(key)

        # choose deepseek-coder-1.3b-instruct
        GEMINI_API_KEY  = "AIzaSyADj3EBJ3upeDjlhnfLB6-3uEfoaLGPyug"
        # model = sdk.model("deepseek-ai/deepseek-coder-1.3b-instruct")
        # choose gemma-3-4b-it
        self.client = sdk.model(model_name)
        self.model = model_name

        # model = sdk.model("google/gemini-2.5-flash",GEMINI_API_KEY)
        # model = sdk.model("google/gemini-3-pro-preview",GEMINI_API_KEY)
        # choose mistral_7b_0-3_oh-dcft-v3.1-gemini-1.5-flash
        # model = sdk.model("mlfoundations-dev/mistral_7b_0-3_oh-dcft-v3.1-gemini-1.5-flash",GEMINI_API_KEY)
        # choose gpt-4o
        # model = sdk.model("openai/gpt-4o")
        # model = sdk.model("Qwen/Qwen3-4B")

        

    def system_message(self, message: str) -> any:
        return {"role": "system", "content": message}

    def user_message(self, message: str) -> any:
        return {"role": "user", "content": message}

    def assistant_message(self, message: str) -> any:
        return {"role": "assistant", "content": message}
    

    def generate_sql(self, question: str) -> str:        # Use the super generate_sql
        sql = super().generate_sql(question)

        # Replace "\_" with "_"
        sql = sql.replace("\\_", "_")
        print("Generated SQL:", sql)
        return sql

    # REQUIRED: how Vanna sends prompts to your LLM
    def submit_prompt(self, prompt, **kwargs) -> str:
        output = self.client.run([
            {
                "role": "user",
                "content": prompt
            }
        ])

        output = list(output)
        print("LLM Output:", output)
        if output[1]:
            return output[0]["content"]
        else:
            raise Exception("Model Error: " + str(output[1]))