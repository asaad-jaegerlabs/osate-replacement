package ResourceBudget {
    private import Safety::*;

    part def Subsystem {
        attribute power_watts : ScalarValues::Real;
        attribute mass_kg : ScalarValues::Real;
    }

    part system {
        attribute powerCapacity_watts : ScalarValues::Real = 100.0;
        attribute massCapacity_kg : ScalarValues::Real = 10.0;

        part navigation : Subsystem {
            attribute :>> power_watts = 35.0;
            attribute :>> mass_kg = 3.0;
        }
        part communication : Subsystem {
            attribute :>> power_watts = 40.0;
            attribute :>> mass_kg = 4.0;
        }
        part payload : Subsystem {
            attribute :>> power_watts = 30.0;
            attribute :>> mass_kg = 4.5;
        }
    }
}
