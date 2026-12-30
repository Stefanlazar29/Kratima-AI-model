import runpy


ns = runpy.run_path("model", run_name="tensor_registry")
specs = ns["build_tensor_specs"](2, 16, 32, (1, 2, 3, 4))
registry = ns["materialize_registry"](specs, "cpu")

print("Tensor registry ready.")
print("Available variables: specs, registry")
print("Try: len(registry), registry['blk00.q_proj'].shape")
