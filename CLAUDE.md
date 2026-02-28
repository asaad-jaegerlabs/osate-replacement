# OSATE2

Eclipse-based AADL (Architecture Analysis and Design Language) tooling environment. Built with Maven/Tycho as an Eclipse plugin ecosystem.

## Build

Requires: **JDK 21**, **Maven 3**

```bash
# Full build (products + update site)
mvn -s releng/osate.releng/seisettings.xml clean verify -Pfull -DfailIfNoTests=false

# PR / local build (no products, faster)
mvn -s releng/osate.releng/seisettings.xml clean verify -Plocal -Dpr.build=true -DfailIfNoTests=false

# With code coverage
mvn -s releng/osate.releng/seisettings.xml clean verify -Plocal -Dpr.build=true -DfailIfNoTests=false -Dcodecoverage=true

# With SpotBugs
mvn ... -Dspotbugs=true
```

**Note:** UI tests require a display server (Xvnc on Linux CI). On Windows/Mac with a display, they run directly.

## Architecture

Multi-module Maven/Tycho reactor. Each module is an Eclipse plugin or feature.

| Module | Purpose |
|--------|---------|
| `core/` | AADL2 metamodel, Xtext grammar, parser, instantiation, workspace, UI |
| `analyses/` | Flow analysis, resource budgets, architecture analysis, bin packing, code gen checker |
| `emv2/` | Error Model V2 annex |
| `alisa/` | ALISA workbench (requirements, verification, assurance) |
| `ge/` | Graphical Editor |
| `ba/` | Behavior Annex |
| `examples/` | Example AADL models |
| `releng/` | Build infrastructure: parent POM, target platform, product definition, update site |

## Key Build Files

- `releng/org.osate.build.main/pom.xml` - Parent POM with all plugin/dependency versions
- `releng/org.osate.build.target/` - Eclipse target platform definition
- `releng/org.osate.build.product/` - Product build (standalone OSATE)
- `releng/org.osate.build.repository/` - P2 update site
- `releng/osate.releng/seisettings.xml` - Maven settings (required for all builds)

## Key Technologies

- **Tycho 4.0.13** - Maven/Eclipse integration for OSGi plugin builds
- **Xtext 2.39.0** - Grammar/parser framework for AADL language
- **Xtend** - Extended Java used in some source files (compiles to `xtend-gen/`)
- **Eclipse 2025-06** - Target platform version
- **Java 21** - Source and runtime level

## Code Conventions

- Plugins follow OSGi bundle structure: `META-INF/MANIFEST.MF`, `plugin.xml`, `feature.xml`
- Test plugins are named `org.osate.*.tests`
- Generated code lives in `src-gen/` and `xtend-gen/` directories — do not edit these
- Source encoding: UTF-8
- License: EPL-2.0

## Testing

Tests run via Tycho Surefire inside an Eclipse OSGi runtime:

```bash
# Run all tests (part of verify)
mvn -s releng/osate.releng/seisettings.xml verify -Plocal -Dpr.build=true -DfailIfNoTests=false

# Test reports
# JUnit XML: **/target/surefire-reports/*.xml
# JaCoCo: releng/org.osate.build.coverage.report/target/site/jacoco-aggregate/
```

## Gotchas

- Always use `-s releng/osate.releng/seisettings.xml` for Maven — build will fail without it
- The `-Pfull` profile builds products and update site; `-Plocal -Dpr.build=true` skips them (faster)
- `-DfailIfNoTests=false` is needed because not all plugins have tests
- `src-gen/` and `xtend-gen/` are generated — regenerate with the build, never hand-edit
- Version is managed centrally; see `releng/version-management/` and `releng/scripts/`
- SonarCloud analysis runs automatically on CI (Jenkins)
