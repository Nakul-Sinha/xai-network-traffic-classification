# Top-level entry point: every target runs the same target in Experiments/Makefile.
#   make all   - regenerate every synthetic-benchmark table and figure from a clean checkout
TARGETS = all test e1 crosscheck data audit rm extra e5 figures realdata bytelevel etbert clean

.PHONY: $(TARGETS)
$(TARGETS):
	$(MAKE) -C Experiments $@
