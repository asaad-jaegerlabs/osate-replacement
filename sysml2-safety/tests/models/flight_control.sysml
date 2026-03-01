package FlightControlSystem {
    private import Safety::*;

    port def SensorPort {
        out attribute airspeed : ScalarValues::Real;
    }

    port def CommandPort {
        in attribute pitchCmd : ScalarValues::Real;
    }

    port def ActuatorPort {
        out attribute deflection : ScalarValues::Real;
    }

    part def AirDataComputer {
        port dataOut : SensorPort;
        attribute processingDelay_ms : ScalarValues::Real = 5.0;
        attribute power_watts : ScalarValues::Real = 15.0;
        attribute mass_kg : ScalarValues::Real = 2.3;

        state def ADCModes {
            state operational;
            state stale {
                @failureState;
            }
        }
    }

    part def FlightController {
        port sensorIn : SensorPort;
        port cmdOut : CommandPort;
        attribute processingDelay_ms : ScalarValues::Real = 10.0;
        attribute power_watts : ScalarValues::Real = 25.0;
        attribute mass_kg : ScalarValues::Real = 1.8;
        attribute mips : ScalarValues::Real = 45.0;
        attribute mipsCapacity : ScalarValues::Real = 100.0;

        state def ControllerModes {
            state active;
            state degraded {
                @failureState;
            }
            state failed {
                @failureState;
            }
            transition active then degraded;
            transition degraded then failed;
        }
    }

    part def Actuator {
        port cmdIn : CommandPort;
        port position : ActuatorPort;
        attribute processingDelay_ms : ScalarValues::Real = 2.0;
        attribute power_watts : ScalarValues::Real = 50.0;
        attribute mass_kg : ScalarValues::Real = 5.0;

        state def ActuatorModes {
            state operational;
            state jammed {
                @failureState;
            }
        }
    }

    part flightControlSystem {
        attribute powerCapacity_watts : ScalarValues::Real = 200.0;
        attribute massCapacity_kg : ScalarValues::Real = 25.0;

        part adc : AirDataComputer;
        part fc : FlightController;
        part backupFc : FlightController;
        part actuator : Actuator;

        connection adcToFc connect adc.dataOut to fc.sensorIn;
        connection adcToBackup connect adc.dataOut to backupFc.sensorIn;
        connection fcToActuator connect fc.cmdOut to actuator.cmdIn;
        connection backupToActuator connect backupFc.cmdOut to actuator.cmdIn;

        requirement <'H-1'> lossOfControl {
            doc /* Loss of aircraft pitch control */
            @hazard {
                severity = "Catastrophic";
                likelihood = "Extremely Improbable";
                phase = "Flight";
            }
            @dalAssignment { level = "A"; }
            subject flightControlSystem;
        }

        requirement <'H-2'> erroneousAirspeed {
            doc /* Erroneous airspeed data provided to flight controller */
            @hazard {
                severity = "Hazardous";
                likelihood = "Remote";
                phase = "Flight";
            }
            subject adc;
        }

        @latencyBudget { maxLatency_ms = 25.0; }
    }
}
