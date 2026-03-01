/**
 * Personal Assistant — Safety-Annotated Model (SysML v2)
 *
 * Consolidated from PA_System, PA_Hardware, PA_Agents, PA_Requirements,
 * and PA_FrontendServices models. Annotated with Safety metadata for
 * automated FHA, FTA, FMEA, latency, and resource budget analysis.
 *
 * Architecture: 3-node edge computing
 *   Jetson Orin Nano  — Vision & thermal AI inference
 *   Jetson Xavier NX   — Agent runtime, database, API gateway
 *   Raspberry Pi 4     — IoT gateway, MQTT broker, fallback monitor
 *
 * Source: ~/JaegerLLC/JaegerSystems/PersonalAssistant/models/sysmlv2/
 */
package PersonalAssistantSafety {
    private import Safety::*;

    // ═══════════════════════════════════════════════════════════════════
    //  PORT DEFINITIONS
    // ═══════════════════════════════════════════════════════════════════

    port def DataPort {
        out attribute data : ScalarValues::Real;
    }

    // ═══════════════════════════════════════════════════════════════════
    //  PART DEFINITIONS — Services & Agents (run on Xavier NX)
    // ═══════════════════════════════════════════════════════════════════

    part def APIGateway {
        doc /* FastAPI 0.110+ server — single entry point for REST + WebSocket.
             * JWT auth, rate limiting (30 msg/min chat, 20 req/min agent).
             * Traces to: services/api-gateway/main.py */

        port requestOut : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 10.0;
        attribute power_watts : ScalarValues::Real = 2.0;

        state def Modes {
            state operational;
            state unresponsive {
                @failureState;
            }
            state overloaded {
                @failureState;
            }
        }
    }

    part def Orchestrator {
        doc /* Central coordinator: intent classification (Claude API) →
             * DAG decomposition → parallel dispatch → response synthesis.
             * 30s timeout per agent. 5.0e-3 failure rate per Claude call.
             * Traces to: agents/orchestrator/orchestrator.py */

        port requestIn : DataPort;
        port healthOut : DataPort;
        port investmentOut : DataPort;
        port visionOut : DataPort;
        port childcareOut : DataPort;
        port schedulerOut : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 2050.0;
        attribute power_watts : ScalarValues::Real = 3.0;

        state def Modes {
            state operational;
            state errorRecovery {
                @failureState;
            }
            state timeout {
                @failureState;
            }
        }
    }

    part def HealthTracker {
        doc /* Supplement logging, bloodwork analysis, biomarker trending.
             * SAFETY-CRITICAL: Must warn on dangerous supplement interactions
             * (e.g., aspirin + warfarin). Cross-references interaction database.
             * Traces to: agents/health-tracker/health_tracker.py */

        port requestIn : DataPort;
        port dbOut : DataPort;
        port childcareOut : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 5000.0;
        attribute power_watts : ScalarValues::Real = 1.0;

        state def Modes {
            state operational;
            state interactionMissed {
                @failureState;
            }
            state staleData {
                @failureState;
            }
        }
    }

    part def Investment {
        doc /* Portfolio tracking, market briefings, position analysis.
             * SAFETY-CRITICAL: NEVER auto-executes trades (REQ-AGT-004).
             * Human confirmation required for all trade actions.
             * Traces to: agents/investment/investment_agent.py */

        port requestIn : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 5000.0;
        attribute power_watts : ScalarValues::Real = 1.0;

        state def Modes {
            state operational;
            state tradeGateFailure {
                @failureState;
            }
            state apiUnavailable {
                @failureState;
            }
        }
    }

    part def HomeVision {
        doc /* Camera-based home intelligence: cleanliness scoring (1-10),
             * lost item tracking via sighting ledger, chore list generation.
             * PRIVACY: Skips analysis if person detected in frame.
             * Traces to: agents/home-vision/home_vision_agent.py */

        port agentIn : DataPort;
        port visionIn : DataPort;
        port thermalIn : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 50.0;
        attribute power_watts : ScalarValues::Real = 1.0;

        state def Modes {
            state operational;
            state privacyViolation {
                @failureState;
            }
            state analysisTimeout {
                @failureState;
            }
        }
    }

    part def Childcare {
        doc /* Childcare scheduling, coverage gap detection, emergency cascades.
             * Coordinates with scheduler (parent calendars), meal planner
             * (allergy-safe meals), and health tracker (pediatric data).
             * Traces to: agents/childcare/childcare_agent.py */

        port orchestratorIn : DataPort;
        port healthIn : DataPort;
        port schedulerIn : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 5000.0;
        attribute power_watts : ScalarValues::Real = 1.0;

        state def Modes {
            state operational;
            state gapMissed {
                @failureState;
            }
            state cascadeFailure {
                @failureState;
            }
        }
    }

    part def Scheduler {
        doc /* Calendar management, time-blocking, free-slot optimization.
             * Provides parent work schedules to childcare agent.
             * Traces to: agents/scheduler/scheduler_agent.py */

        port requestIn : DataPort;
        port childcareOut : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 3000.0;
        attribute power_watts : ScalarValues::Real = 1.0;

        state def Modes {
            state operational;
            state conflictUndetected {
                @failureState;
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  PART DEFINITIONS — Vision & Thermal (run on Orin Nano)
    // ═══════════════════════════════════════════════════════════════════

    part def VisionProcessor {
        doc /* Two-tier vision: Tier 1 YOLOv8-nano on Orin GPU (<30ms),
             * Tier 2 Claude Vision API (80ms typical, 20% escalation).
             * Traces to: services/vision-pipeline/vision_pipeline.py */

        port cameraIn : DataPort;
        port analysisOut : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 30.0;
        attribute power_watts : ScalarValues::Real = 5.0;

        state def Modes {
            state operational;
            state gpuCrash {
                @failureState;
            }
            state inferenceTimeout {
                @failureState;
            }
        }
    }

    part def ThermalProcessor {
        doc /* FLIR Lepton 3.5 thermal frame processing on Orin Nano.
             * Occupancy detection (confidence >=0.85), hot spot alerts (>80C).
             * Privacy-preserving: no identifiable imagery in thermal data.
             * Traces to: hardware/firmware/orin_nano/thermal_processor */

        port thermalIn : DataPort;
        port analysisOut : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 20.0;
        attribute power_watts : ScalarValues::Real = 2.0;

        state def Modes {
            state operational;
            state sensorMalfunction {
                @failureState;
            }
            state alertDelayed {
                @failureState;
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  PART DEFINITIONS — Data Infrastructure (on Xavier NX)
    // ═══════════════════════════════════════════════════════════════════

    part def PostgresDB {
        doc /* PostgreSQL 16 + TimescaleDB (hypertables for time-series) +
             * pgvector (semantic search, 1536-dim cosine).
             * Retention: biomarkers 2yr, telemetry 90d, sightings 30d.
             * Traces to: infrastructure/docker/docker-compose.yml */

        port queryIn : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 10.0;
        attribute power_watts : ScalarValues::Real = 5.0;

        state def Modes {
            state operational;
            state connectionLost {
                @failureState;
            }
            state diskFull {
                @failureState;
            }
        }
    }

    part def RedisCache {
        doc /* Redis 7 — caching and message queue. 256MB max, allkeys-lru.
             * Traces to: infrastructure/docker/docker-compose.yml */

        attribute power_watts : ScalarValues::Real = 1.0;

        state def Modes {
            state operational;
            state evictionOverload {
                @failureState;
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  PART DEFINITIONS — IoT & Sensors (on RPi 4)
    // ═══════════════════════════════════════════════════════════════════

    part def MQTTBroker {
        doc /* Mosquitto 2.0 MQTT broker on RPi 4. QoS 1 delivery >=99.9%.
             * Bridges ESP32 sensor data to Xavier NX services.
             * Traces to: infrastructure/docker/mosquitto.conf */

        port sensorIn : DataPort;
        port dataOut : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 5.0;
        attribute power_watts : ScalarValues::Real = 1.0;

        state def Modes {
            state operational;
            state brokerDown {
                @failureState;
            }
        }
    }

    part def RPi4Gateway {
        doc /* Raspberry Pi 4 (4GB) — IoT gateway and fallback monitor.
             * Buffers up to 24 hours of sensor data when offline.
             * UPS-backed for graceful DB shutdown (10 min minimum).
             * Traces to: hardware/firmware/rpi_hub/ */

        port mqttIn : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 5.0;
        attribute power_watts : ScalarValues::Real = 3.0;

        state def Modes {
            state operational;
            state offlineBufferFull {
                @failureState;
            }
            state mqttDisconnect {
                @failureState;
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  PART DEFINITIONS — Sensors & Cameras
    // ═══════════════════════════════════════════════════════════════════

    part def SensorCluster {
        doc /* 4x ESP32-S3 sensor nodes:
             *   Kitchen: BME280 temp/humidity, HX711 load cell, NFC
             *   Bedroom: SHT40, SCD41 CO2, BH1750 light
             *   Gym: MPU6050 IMU x2, MAX30102 heart rate
             *   Scale: 4x50kg load cells, AD5933 bioimpedance
             * MQTT publish intervals: 1s (gym) to 60s (bedroom).
             * Traces to: hardware/firmware/sensor_node/ */

        port telemetryOut : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 5.0;
        attribute power_watts : ScalarValues::Real = 4.0;

        state def Modes {
            state operational;
            state sensorDrift {
                @failureState;
            }
            state wifiDisconnect {
                @failureState;
            }
        }
    }

    part def Camera {
        doc /* 3x ESP32-CAM (640x480) + 3x existing IP cameras (1080p RTSP).
             * PRIVACY: No cameras in bedrooms, bathrooms, or private spaces.
             * Locations: kitchen counter, closet shelf, garage bench,
             * living room, hallway, front door.
             * Traces to: hardware/firmware/esp32_cam/ */

        port streamOut : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 5.0;
        attribute power_watts : ScalarValues::Real = 3.0;

        state def Modes {
            state operational;
            state streamTimeout {
                @failureState;
            }
        }
    }

    part def FLIRCamera {
        doc /* FLIR Lepton 3.5 ADK — 160x120 thermal, 8-14um LWIR.
             * Range: -10C to 140C, accuracy +/-5C, FOV 57 deg, 9fps.
             * USB to Orin Nano. Privacy-preserving: no visual identification.
             * Use cases: occupancy, stove safety, sleep thermal, activity. */

        port thermalOut : DataPort;
        attribute processingDelay_ms : ScalarValues::Real = 5.0;
        attribute power_watts : ScalarValues::Real = 1.0;

        state def Modes {
            state operational;
            state sensorFault {
                @failureState;
            }
            state calibrationDrift {
                @failureState;
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  PART DEFINITIONS — Network Infrastructure
    // ═══════════════════════════════════════════════════════════════════

    part def ManagedSwitch {
        doc /* Microchip Sparx-5i VSC7558 — 24x1G + 4x10G, L2/L3.
             * VLAN1 Home LAN, VLAN10 IoT/Sensors, VLAN20 Cameras,
             * VLAN30 Compute. QoS: RTSP AF41, MQTT EF, API AF31. TSN. */

        attribute power_watts : ScalarValues::Real = 15.0;

        state def Modes {
            state operational;
            state portDown {
                @failureState;
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    //  SYSTEM ASSEMBLY
    // ═══════════════════════════════════════════════════════════════════

    part personalAssistantSystem {
        doc /* Three-node edge computing personal assistant system.
             * Power budget: 100W always-on.
             * Latency: 12s single-agent, 20s multi-agent, 3s thermal alert.
             * Availability target: 99.5% (44 hr/yr downtime max).
             * Cloud dependency: Claude API only. */

        // ── Resource Capacity ────────────────────────────────────────
        attribute powerCapacity_watts : ScalarValues::Real = 100.0;

        // ── Services & Agents (Xavier NX) ────────────────────────────
        part apiGateway : APIGateway;
        part orchestrator : Orchestrator;
        part healthTracker : HealthTracker;
        part investment : Investment;
        part homeVision : HomeVision;
        part childcare : Childcare;
        part scheduler : Scheduler;

        // ── Vision & Thermal (Orin Nano) ─────────────────────────────
        part visionProcessor : VisionProcessor;
        part thermalProcessor : ThermalProcessor;

        // ── Data Infrastructure (Xavier NX) ──────────────────────────
        part postgres : PostgresDB;
        part redis : RedisCache;

        // ── IoT & Sensors (RPi 4) ────────────────────────────────────
        part mqttBroker : MQTTBroker;
        part rpi4 : RPi4Gateway;
        part sensorCluster : SensorCluster;

        // ── Cameras ──────────────────────────────────────────────────
        part camera : Camera;
        part flirCamera : FLIRCamera;

        // ── Network ──────────────────────────────────────────────────
        part managedSwitch : ManagedSwitch;

        // ═════════════════════════════════════════════════════════════
        //  CONNECTIONS — Data Flow Paths
        // ═════════════════════════════════════════════════════════════

        // User request flow (Xavier NX internal)
        connection gwToOrch connect
            apiGateway.requestOut to orchestrator.requestIn;
        connection orchToHealth connect
            orchestrator.healthOut to healthTracker.requestIn;
        connection orchToInvest connect
            orchestrator.investmentOut to investment.requestIn;
        connection orchToVision connect
            orchestrator.visionOut to homeVision.agentIn;
        connection orchToChildcare connect
            orchestrator.childcareOut to childcare.orchestratorIn;
        connection orchToScheduler connect
            orchestrator.schedulerOut to scheduler.requestIn;

        // Data persistence (Xavier NX internal)
        connection healthToDb connect
            healthTracker.dbOut to postgres.queryIn;

        // Vision pipeline (Orin Nano → Xavier NX)
        connection camToProc connect
            camera.streamOut to visionProcessor.cameraIn;
        connection procToVision connect
            visionProcessor.analysisOut to homeVision.visionIn;

        // Thermal pipeline (Orin Nano → Xavier NX)
        connection flirToProc connect
            flirCamera.thermalOut to thermalProcessor.thermalIn;
        connection thermalToVision connect
            thermalProcessor.analysisOut to homeVision.thermalIn;

        // Sensor ingestion (ESP32 → RPi 4)
        connection sensorToMqtt connect
            sensorCluster.telemetryOut to mqttBroker.sensorIn;
        connection mqttToRpi connect
            mqttBroker.dataOut to rpi4.mqttIn;

        // Cross-agent data flows
        connection healthToChildcare connect
            healthTracker.childcareOut to childcare.healthIn;
        connection schedToChildcare connect
            scheduler.childcareOut to childcare.schedulerIn;

        // ═════════════════════════════════════════════════════════════
        //  HAZARD REQUIREMENTS
        // ═════════════════════════════════════════════════════════════

        requirement <'H-PA-1'> systemUnavailability {
            doc /* Complete loss of system availability to user.
                 * Availability target: 99.5% (max 44 hr downtime/year).
                 * Affects all user-facing functionality. */
            @hazard {
                severity = "Catastrophic";
                likelihood = "Remote";
                phase = "Operation";
            }
            @dalAssignment { level = "A"; }
            subject personalAssistantSystem;
        }

        requirement <'H-PA-2'> dangerousSupplementInteraction {
            doc /* Health tracker fails to warn about dangerous supplement
                 * combination (e.g., blood thinner + aspirin, St. John's Wort
                 * + SSRIs). Could result in adverse health event. */
            @hazard {
                severity = "Hazardous";
                likelihood = "Remote";
                phase = "Operation";
            }
            subject healthTracker;
        }

        requirement <'H-PA-3'> unauthorizedTradeExecution {
            doc /* Investment agent bypasses human confirmation gate and
                 * auto-executes a financial trade. Violates REQ-AGT-004.
                 * Could result in unintended financial loss. */
            @hazard {
                severity = "Hazardous";
                likelihood = "Extremely Improbable";
                phase = "Operation";
            }
            subject investment;
        }

        requirement <'H-PA-4'> thermalHazardUndetected {
            doc /* FLIR thermal system fails to detect stove or appliance
                 * left on (temperature >80C) within 3-second alert budget.
                 * Could result in kitchen fire or property damage. */
            @hazard {
                severity = "Hazardous";
                likelihood = "Remote";
                phase = "Operation";
            }
            subject flirCamera;
        }

        requirement <'H-PA-5'> privacyViolation {
            doc /* Vision system captures or processes visual frame while a
                 * person is present, violating privacy requirement REQ-VIS-004.
                 * Person-detection skip gate fails to trigger. */
            @hazard {
                severity = "Major";
                likelihood = "Probable";
                phase = "Operation";
            }
            subject camera;
        }

        requirement <'H-PA-6'> childcareCoverageGap {
            doc /* Childcare agent fails to detect scheduling gap, potentially
                 * leaving children without caregiver coverage during work hours.
                 * Emergency cascade does not activate. */
            @hazard {
                severity = "Major";
                likelihood = "Remote";
                phase = "Operation";
            }
            subject childcare;
        }

        requirement <'H-PA-7'> sensorDataLoss {
            doc /* Sensor data buffer overflow during extended offline period
                 * exceeding 24-hour budget. Historical health/environment
                 * data permanently lost. */
            @hazard {
                severity = "Minor";
                likelihood = "Probable";
                phase = "Operation";
            }
            subject sensorCluster;
        }

        // ═════════════════════════════════════════════════════════════
        //  LATENCY BUDGET
        // ═════════════════════════════════════════════════════════════

        @latencyBudget { maxLatency_ms = 12000.0; }
    }
}
