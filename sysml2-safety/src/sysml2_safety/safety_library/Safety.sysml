package Safety {
    doc /* Lightweight safety metadata for inference-first analysis.
         * Users import this package and tag their models minimally.
         * The analysis engine infers everything else from model topology. */

    metadata def hazard {
        doc /* Attach to a requirement to identify it as a hazard. */
        attribute severity : ScalarValues::String;
        attribute likelihood : ScalarValues::String;
        attribute phase : ScalarValues::String;
    }

    metadata def failureState {
        doc /* Tag a state as a failure mode. No attributes needed —
             * the state name becomes the failure mode name. */
    }

    metadata def dalAssignment {
        doc /* Assign a Design Assurance Level (DO-178C/DO-254).
             * If omitted, DAL is auto-derived from hazard severity. */
        attribute level : ScalarValues::String;
    }

    metadata def safetyRelevant {
        doc /* Force-include a port or connection in safety analysis
             * even if inference would skip it. */
    }

    metadata def latencyBudget {
        doc /* Set a maximum end-to-end latency on a flow path endpoint. */
        attribute maxLatency_ms : ScalarValues::Real;
    }

    metadata def failureRate {
        doc /* Optional: attach a failure rate for quantitative FTA. */
        attribute rate_per_hour : ScalarValues::Real;
    }
}
