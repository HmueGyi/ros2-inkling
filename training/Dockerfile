# Same vLLM build that was verified with Inkling-2-Mini on the DGX Spark (transformers 5.24, torch 2.14).
FROM vllm/vllm-openai@sha256:e72944ef5ab9d1b91228d066117595847e94bf95321018a2119e70e8ba643ff6
# --no-deps: a plain `pip install peft` tries to replace the image's NVIDIA/torch libraries.
RUN pip install --no-deps --root-user-action=ignore peft==0.22.0
ENTRYPOINT []
