<div class="modal fade" id="runAgentModal" tabindex="-1" aria-labelledby="runAgentModalLabel" aria-hidden="true">
    <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content glass-surface rounded-4 border-0 p-2">
            <div class="modal-header border-0 pb-0">
                <div>
                    <h5 class="modal-title fw-bold text-dark" id="runAgentModalLabel">Run Rights402 Agent</h5>
                    <p class="text-secondary small mb-0">Set your task, budget, and licence rules for automated selection.</p>
                </div>
                <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
            </div>

            <form action="{{ route('agent.run') }}" method="POST">
                @csrf
                <div class="modal-body pt-4">
                    <!-- Task Description -->
                    <div class="mb-3">
                        <label for="taskInput" class="form-label small fw-semibold text-dark">Task Description</label>
                        <textarea
                            class="form-control rounded-3"
                            id="taskInput"
                            name="task"
                            rows="3"
                            placeholder="e.g., I need a clean hero banner for a commercial fintech landing page..."
                            required
                        ></textarea>
                    </div>

                    <!-- Max Budget in XLM -->
                    <div class="mb-3">
                        <label for="budgetInput" class="form-label small fw-semibold text-dark">Maximum Budget (XLM)</label>
                        <div class="input-group">
                            <input
                                type="number"
                                step="0.25"
                                min="0.5"
                                class="form-control rounded-start-3"
                                id="budgetInput"
                                name="max_budget"
                                value="5.00"
                                required
                            >
                            <span class="input-group-text bg-white text-secondary rounded-end-3">XLM</span>
                        </div>
                    </div>

                  <!-- Licence Preference -->
                <div class="mb-2">
                    <label class="form-label small fw-semibold text-dark d-block">Required Licence Permissions</label>

                    <div class="form-check form-switch mb-2">
                        <input class="form-check-input" type="checkbox" role="switch" id="commercialOnly" name="commercial_only" value="1" checked>
                        <label class="form-check-label small text-secondary" for="commercialOnly">
                            Require commercial use licence
                        </label>
                    </div>

                    <div class="form-check form-switch">
                        <input class="form-check-input" type="checkbox" role="switch" id="derivativeUse" name="derivative_use" value="1">
                        <label class="form-check-label small text-secondary" for="derivativeUse">
                            Sampling / remix allowed (derivative use)
                        </label>
                    </div>
                </div>
            </form>
        </div>
    </div>
</div>