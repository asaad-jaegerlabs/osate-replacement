package SimpleRedundancy {
    private import Safety::*;

    port def DataPort {
        out attribute value : ScalarValues::Real;
    }

    part def Sensor {
        port dataOut : DataPort;
        state def SensorModes {
            state ok;
            state failed { @failureState; }
        }
    }

    part def Processor {
        port dataIn : DataPort;
        state def ProcessorModes {
            state ok;
            state failed { @failureState; }
        }
    }

    part redundantSystem {
        part sensorA : Sensor;
        part sensorB : Sensor;
        part sensorC : Sensor;
        part processor : Processor;

        connection aToProc connect sensorA.dataOut to processor.dataIn;
        connection bToProc connect sensorB.dataOut to processor.dataIn;
        connection cToProc connect sensorC.dataOut to processor.dataIn;

        requirement <'H-R1'> lossOfData {
            @hazard { severity = "Major"; likelihood = "Remote"; phase = "Operation"; }
            subject processor;
        }
    }
}
