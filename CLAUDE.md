# Project Guidelines

## Language Requirements
- Use English only for all code comments, documentation, and commit messages
- All function names, variable names, and identifiers should be in English
- Error messages and log outputs should be in English

## Code Style
- Follow PEP 8 for Python code
- Use type hints where appropriate
- Keep functions focused and single-purpose
- Add docstrings to all functions and classes

## Project Structure
- Place all Azure Functions in the `functions/` directory
- Each function should be in its own file
- Use descriptive file names that match the function purpose

## Testing
- Test all functions locally before deployment using `func start`
- Use the `test.http` file for HTTP endpoint testing
- Verify error handling for edge cases

## Security
- Never commit secrets or keys to the repository
- Use Managed Identity for Azure resource access when possible
- Store sensitive configuration in environment variables or Key Vault
