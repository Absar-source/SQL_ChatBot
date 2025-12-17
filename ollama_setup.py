from vanna.ollama import Ollama
from vanna.chromadb import ChromaDB_VectorStore


# from transformers import AutoTokenizer, AutoModelForCausalLM
# import torch

# def download_llama(model_name="meta-llama/Llama-2-7b-chat-hf", save_dir="./llama_model"):
#     """
#     Downloads the specified LLaMA model and tokenizer from Hugging Face and saves them locally.

#     Args:
#         model_name (str): The name of the model on Hugging Face.
#         save_dir (str): Directory to save the model locally.
#     """

#     print(f"🔹 Downloading model: {model_name}")
#     print(f"🔹 Saving to: {save_dir}")

#     # Load tokenizer
#     tokenizer = AutoTokenizer.from_pretrained(model_name, use_auth_token=True)
    
#     # Load model
#     model = AutoModelForCausalLM.from_pretrained(
#         model_name,
#         torch_dtype=torch.float16,
#         device_map="auto",
#         use_auth_token=True,
#         low_cpu_mem_usage=True
#     )

#     # Save locally
#     tokenizer.save_pretrained(save_dir)
#     model.save_pretrained(save_dir)

#     print("✅ Model and tokenizer downloaded successfully!")

# if __name__ == "__main__":
#     # Change to any variant you want (like Llama-3-8b)
#     # e.g., "meta-llama/Meta-Llama-3-8B"
#     model_name = "meta-llama/Meta-Llama-3-8B"
#     download_llama(model_name)

#     model_path = "./llama_model"  # Path where you saved it

#     # Load tokenizer and model
#     tokenizer = AutoTokenizer.from_pretrained(model_path)
#     model = AutoModelForCausalLM.from_pretrained(
#         model_path,
#         dtype=torch.float16,  # use float16 for GPU memory efficiency
#         device_map="auto"  # automatically use GPU if available
#     )
#     prompt = "Write a short story about a robot who learns emotions."

#     inputs = tokenizer(prompt, return_tensors="pt").to(model.device)

#     # Generate text
#     outputs = model.generate(
#         **inputs,
#         max_new_tokens=200,
#         temperature=0.7,
#         top_p=0.9,
#         do_sample=True
#     )

#     print(tokenizer.decode(outputs[0], skip_special_tokens=True))



