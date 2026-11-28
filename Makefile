# Common tasks. Run `make help`.
HOST ?=
.PHONY: help sources data install lint bench-validate clean

help:            ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*## /\t/' | column -t -s "$$(printf '\t')"

sources:         ## clone the official ROS 2 sources (~5.5 GB) into dataset/sources
	./scripts/fetch_sources.sh

data:            ## build rag/corpus.jsonl, dataset/out and training/data
	./scripts/build_data.sh

install:         ## install ros2gen, ros2agent, ros2claude here, or on HOST=user@host
	./scripts/install.sh $(HOST)

lint:            ## static checks (shell, Python, JSON, executables)
	./scripts/lint.sh

bench-validate:  ## grade bench2 reference solutions (run on the GPU machine after `make install`)
	./eval/bench2/validate.sh

clean:           ## remove generated files (keeps sources)
	rm -rf dataset/out rag/corpus.jsonl training/data training/brev_run
