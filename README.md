# 🏛️ Lean Chat with Aristotle

A [Streamlit](https://streamlit.io/)-based interactive chat application that integrates [Lean 4](https://lean-lang.org/) theorem proving with [Harmonic's Aristotle](https://aristotle.harmonic.fun/) code generation and OpenAI-backed explanations.

![](aristotle_chat.png)

## Features

✨ **Natural Language to Lean**: describe a theorem in plain English and get complete Lean 4 code

🔧 **Proof Completion**: provide incomplete Lean code with `sorry` statements and have Aristotle fill them in

💡 **AI Explanations**: receive clear, natural language explanations of generated proofs via OpenAI

🎨 **Code Display**: clean Lean 4 code display using Streamlit's built-in code viewer

🔍 **Lean Diagnostics**: validation and error checking of generated Lean code

💬 **Chat Interface**: interactive conversation history with streaming responses

📂 **Project Management**: browse and explain recent Aristotle proof attempts from a dropdown list

📖 **Explain Recent Proofs**: select any recent project and get an AI-generated explanation of the proof

## Prerequisites

- **Python**: 3.10 or higher
- **Lean 4**: installation optional for diagnostics
- **Lake**: Lean's build tool (comes with Lean 4)
- **OpenAI API Key**: required for natural language explanations
- **Aristotle**: Python library for Lean code generation

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/JGalego/AristotleChat.git
cd AristotleChat
```

### 2. Install uv

Install `uv` if you haven't already:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

The project uses PEP 723 inline script metadata, so `uv` will automatically handle all dependencies when running the application.

### 3. Configure environment variables

Set your OpenAI API key (optional):

```bash
export OPENAI_API_KEY="your-api-key-here"
```

### 4. Install Lean 4 (Optional)

For diagnostics functionality, install Lean 4:

```bash
curl https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -sSf | sh
```

#### Set up Mathlib

The project includes Lean configuration with Mathlib. After installing Lean, download the pre-compiled Mathlib artifacts:

```bash
lake exe cache get
```

This downloads cached builds and avoids hours of compilation time.

## Usage

### Running the Application

Run the application with `uv` (automatically installs dependencies):

```bash
uv run streamlit run aristotle_chat.py
```

### Using the Chat Interface

1. **Natural Language Input**: 
   - Type a mathematical statement or theorem description
   - Example: `Prove that for all natural numbers n, n + 0 = n`

2. **Formal Lean Input**:
   - Provide incomplete Lean 4 code with `sorry` statements
   - Aristotle will complete the proof

3. **View Results**:
   - Generated Lean code with syntax highlighting
   - Natural language explanation
   - Diagnostics and goal analysis (if available)

4. **Browse Recent Projects**:
   - View recent Aristotle proof attempts in the sidebar dropdown
   - Select a project to work with
   - Click "📖 Explain This Project" to get an AI explanation of any recent proof

### Example Interactions

#### Natural Language to Lean

**User Input:**
```
Prove that the sum of two even numbers is even
```

**Generated Output:**
- Complete Lean 4 proof
- Explanation of the proof strategy
- Step-by-step reasoning

#### Proof Completion

**User Input:**
```lean
theorem add_comm (n m : Nat) : n + m = m + n := by
  sorry
```

**Generated Output:**
- Complete proof with tactics
- Explanation of each tactic
- Goal state analysis

## Project Structure

```
aristotle_chat/
├── aristotle_chat.py     # Main application
└── README.md             # This file
```

### Key Components

- **Configuration**: Streamlit page setup and OpenAI client initialization
- **Code Display**: Streamlit's built-in code viewer for Lean 4
- **LeanInfoTree**: Integration with Lean's InfoTree for diagnostics
- **Aristotle Integration**: Async functions for code generation and project management
- **OpenAI Integration**: Natural language explanation generation
- **Streamlit UI**: Interactive chat interface with message rendering
- **Project Browser**: Dropdown to select and explain recent Aristotle projects

## Configuration

### OpenAI Settings

The application uses the `gpt-4o` model by default. Modify in the code:

```python
response = client.chat.completions.create(
    model="gpt-4o",  # Change model here
    messages=messages,
    temperature=0.7,  # Adjust creativity
    max_tokens=1000   # Adjust response length
)
```

### Streamlit Settings

Page configuration can be modified at the top of the script:

```python
st.set_page_config(
    page_title="Lean Chat with Aristotle",
    page_icon="🏛️",
    layout="wide"
)
```

## Features in Detail

### Syntax Highlighting

Custom highlighting for:
- Keywords (`theorem`, `lemma`, `def`, etc.)
- Tactics (`intro`, `apply`, `rw`, etc.)
- Comments (line and block)
- Strings
- Type names

### InfoTree Integration

When available, provides:
- Hover information at cursor positions
- Diagnostic messages (errors, warnings)
- Goal state analysis
- Proof step counting

### Aristotle Integration

Supports two input modes:
- **Informal**: Natural language descriptions → Complete Lean code
- **Formal**: Incomplete Lean code → Filled proofs

## Troubleshooting

### OpenAI API Key Issues

**Error**: "`OPENAI_API_KEY` environment variable not set!"

**Solution**: Export your API key before running:
```bash
export OPENAI_API_KEY="your-key-here"
```

### Lean Not Found

**Error**: Lean commands fail

**Solution**: Ensure Lean 4 is installed and in your PATH:
```bash
lean --version
lake --version
```

### Aristotle Errors

**Error**: Proof generation fails

**Solution**: 
- Check your internet connection (Aristotle may need external resources)
- Ensure aristotlelib is up to date: `uv pip install -U aristotlelib`
- Simplify your input if it's too complex

### Streamlit Port Already in Use

**Error**: Port 8501 already in use

**Solution**: Specify a different port:
```bash
uv run streamlit run aristotle_chat.py --server.port 8502
```

## Development

### Adding New Features

The codebase is organized into clear sections:
1. Configuration
2. Syntax Highlighting
3. InfoTree Integration
4. Aristotle Integration
5. OpenAI Integration
6. Streamlit UI

Each section is marked with comment blocks for easy navigation.

### Testing

Test the application with various inputs:
- Simple theorems
- Complex proofs
- Edge cases (malformed input, empty strings)
- Long conversation histories

## Limitations

- InfoTree integration requires a valid Lean project structure
- Proof generation depends on Aristotle's capabilities
- OpenAI explanations require an active API key
- Complex proofs may take significant time to generate

## Contributing

Contributions are welcome! Areas for improvement:
- Enhanced error handling
- More sophisticated InfoTree integration
- Support for additional Lean tactics
- Caching of generated proofs
- Export functionality

## License

MIT LICENSE. See `LICENSE` file for details.

## Resources

- [Lean 4 Documentation](https://lean-lang.org/documentation/)
- [Aristotle Library](https://pypi.org/project/aristotlelib)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [OpenAI API Documentation](https://platform.openai.com/docs/)

---

**Made with 🏛️ for everyone who loves formality.**
