export function validateAuth(values, registering) {
  const errors = {};
  if (registering && values.name.trim().length < 2)
    errors.name = "Enter at least two characters for your name.";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email.trim()))
    errors.email = "Enter a valid email address.";
  if (values.password.length < 8)
    errors.password = "Use at least 8 characters.";
  if (registering && values.confirm !== values.password)
    errors.confirm = "The passwords do not match.";
  return errors;
}
