/* Placeholder translation unit.
 *
 * CMake's add_executable() requires at least one source file, but the real
 * objects for the App image come from a static library linked with
 * --whole-archive (the same way cdk-make builds it). Linking this empty object
 * adds nothing: it defines no symbol and occupies no space worth noting.
 */
