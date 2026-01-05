#!/usr/bin/env python3
"""
Lean Chat App with Aristotle Integration

A Streamlit chat application that:
- Receives text and/or incomplete Lean code
- Generates complete Lean code via Aristotle
- Provides natural language explanations via OpenAI
- Syntax highlights Lean code
- Validates code with Lean diagnostics
"""

# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "aristotlelib >= 0.6.0",
#     "openai >= 2.14.0",
#     "streamlit >= 1.41.1",
# ]
# ///

# Standard imports
import asyncio
import os
import subprocess
import tempfile

from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

# Library imports
import streamlit as st
import aristotlelib

from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

# Constants
DEFAULT_OPENAI_MODEL="gpt-4o"

# ============================================================================
# Configuration
# ============================================================================

st.set_page_config(
    page_title="Lean Chat with Aristotle",
    page_icon="🏛️",
    layout="wide"
)

# Initialize OpenAI client
@st.cache_resource
def get_openai_client():
    """Get cached OpenAI client instance."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        st.error("⚠️ OPENAI_API_KEY environment variable not set!")
        return None
    return OpenAI(api_key=api_key)

# ============================================================================
# Lean Diagnostics Integration
# ============================================================================

class LeanInfoTree:
    """Interact with Lean for diagnostics and proof analysis."""

    def __init__(self, lean_file_path: Path):
        self.lean_file_path = lean_file_path
        self.project_root = self._find_project_root()

    def _find_project_root(self) -> Path:
        """Find the Lean project root by looking for lakefile.lean."""
        current = self.lean_file_path.parent
        while current != current.parent:
            if (current / "lakefile.lean").exists():
                return current
            current = current.parent
        return self.lean_file_path.parent

    def get_diagnostics(self) -> List[Dict[str, Any]]:
        """Get Lean diagnostics (errors, warnings, info) for the file."""
        try:
            # Run lean to check the file
            cmd = ["lake", "env", "lean", str(self.lean_file_path)]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=self.project_root,
                timeout=30,
                check=False
            )

            diagnostics = []

            # Parse stderr for error messages
            if result.stderr:
                lines = result.stderr.split('\n')
                for line in lines:
                    if line.strip():
                        diagnostics.append({
                            'message': line,
                            'severity': 'error' if result.returncode != 0 else 'info'
                        })

            return diagnostics

        except subprocess.TimeoutExpired:
            return [{'message': 'Lean compilation timed out', 'severity': 'error'}]
        except (OSError, subprocess.SubprocessError) as e:
            return [{'message': f'Error running Lean: {e}', 'severity': 'error'}]

    def get_goals(self, code: str) -> List[str]:
        """Extract tactic goals from Lean code."""
        goals = []

        # Simple pattern matching for common goal states
        # In a real implementation, you'd use the LSP to get actual goal states
        if 'sorry' in code or 'admit' in code:
            goals.append("⚠️ Contains incomplete proofs (sorry/admit)")

        # Count proof steps
        tactic_keywords = ['intro', 'apply', 'exact', 'rw', 'simp', 'cases', 'induction']
        tactic_count = sum(code.count(tactic) for tactic in tactic_keywords)
        if tactic_count > 0:
            goals.append(f"✓ Contains {tactic_count} tactic steps")

        return goals

# ============================================================================
# Aristotle Integration
# ============================================================================

def get_recent_aristotle_projects(include_local: bool = False) -> List[str]:
    """Get list of recent Aristotle project names from session state and optionally local files."""
    projects_list = []

    # Get projects from session state
    if 'projects' in st.session_state:
        # Sort by timestamp, most recent first
        projects = sorted(
            st.session_state.projects.items(),
            key=lambda x: x[1]['timestamp'],
            reverse=True
        )
        projects_list.extend([name for name, _ in projects])

    # Optionally include local *_solution.lean and *-output.lean files
    if include_local:
        try:
            current_dir = Path.cwd()
            # Get both *_solution.lean and *-output.lean files
            solution_files = list(current_dir.glob('*_solution.lean'))
            output_files = list(current_dir.glob('*-output.lean'))
            all_files = sorted(
                solution_files + output_files,
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )
            # Add with special prefix to distinguish from session projects
            projects_list.extend([f"[LOCAL] {f.name}" for f in all_files])
        except (OSError, IOError):
            pass

    return projects_list

async def generate_lean_with_aristotle(
    user_input: str,
    input_type: str = "informal",
    existing_code: Optional[str] = None
) -> Dict[str, Any]:
    """
    Generate Lean code using Aristotle.

    Args:
        user_input: Natural language description or incomplete Lean code
        input_type: "informal" for natural language, "formal" for Lean code
        existing_code: Optional existing Lean code for context

    Returns:
        Dictionary with generated code, path, and metadata
    """
    try:
        # Create temporary directory for Lean files
        tmp_dir = Path(tempfile.mkdtemp(prefix="lean_chat_"))

        # Create temp file
        tmp_file = tmp_dir / "input.lean"

        if input_type == "formal" and existing_code:
            # User provided Lean code, possibly incomplete
            tmp_file.write_text(existing_code)

            # Use Aristotle to fill in sorries/complete the proof
            solution_path = await aristotlelib.Project.prove_from_file(
                input_file_path=tmp_file
            )
        else:
            # User provided natural language
            if existing_code:
                # Write existing code as context
                tmp_file.write_text(existing_code)

                solution_path = await aristotlelib.Project.prove_from_file(
                    input_content=user_input,
                    formal_input_context=tmp_file,
                    project_input_type=aristotlelib.ProjectInputType.INFORMAL,
                )
            else:
                # Pure natural language to Lean
                solution_path = await aristotlelib.Project.prove_from_file(
                    input_content=user_input,
                    project_input_type=aristotlelib.ProjectInputType.INFORMAL,
                )

        # Read the generated code
        if solution_path and Path(solution_path).exists():
            generated_code = Path(solution_path).read_text(encoding='utf-8')

            # Store project info in session state
            project_name = tmp_dir.name
            st.session_state.projects[project_name] = {
                'code': generated_code,
                'timestamp': datetime.now().isoformat(),
                'query': user_input,
                'path': str(solution_path)
            }

            return {
                'success': True,
                'code': generated_code,
                'path': solution_path,
                'timestamp': datetime.now().isoformat(),
                'project_name': project_name
            }

        return {
            'success': False,
            'error': 'No solution generated by Aristotle'
        }

    except (OSError, IOError) as e:
        return {
            'success': False,
            'error': str(e)
        }

# ============================================================================
# OpenAI Integration
# ============================================================================

def generate_explanation_with_openai(
    client: OpenAI,
    lean_code: str,
    user_query: str,
    conversation_history: List[ChatCompletionMessageParam] | None = None,
    model: str = DEFAULT_OPENAI_MODEL
) -> str:
    """
    Generate natural language explanation using OpenAI.

    Args:
        client: OpenAI client
        lean_code: The Lean code to explain
        user_query: User's original query
        conversation_history: Previous conversation messages
        model: OpenAI model to use

    Returns:
        Natural language explanation
    """
    if not client:
        return "⚠️ OpenAI client not initialized. Please set OPENAI_API_KEY."

    try:
        # Build messages
        messages: List[ChatCompletionMessageParam] = [
            {
                "role": "system",
                "content": (
                    "You are an expert in Lean 4 theorem proving and formal mathematics. "
                    "Explain Lean code clearly and help users understand proofs. "
                    "Use mathematical notation when helpful. Be concise but thorough."
                )
            }
        ]

        # Add conversation history
        if conversation_history:
            messages.extend(conversation_history)

        # Add current query
        content = (
            f"User query: {user_query}\n\nGenerated Lean code:\n```lean\n{lean_code}\n```\n\n"
            "Please explain this Lean code and how it addresses the user's query."
        )
        messages.append({
            "role": "user",
            "content": content
        })

        response = client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=1000
        )

        return response.choices[0].message.content or "⚠️ No explanation generated."

    except (OSError, IOError) as e:
        return f"⚠️ Error generating explanation: {e}"

# ============================================================================
# Streamlit UI
# ============================================================================

def initialize_session_state():
    """Initialize Streamlit session state."""
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    if 'openai_client' not in st.session_state:
        st.session_state.openai_client = get_openai_client()
    if 'projects' not in st.session_state:
        st.session_state.projects = {}  # Store project_name -> {code, timestamp, query}
    if 'selected_model' not in st.session_state:
        st.session_state.selected_model = DEFAULT_OPENAI_MODEL

def render_message(role: str, content: Dict[str, Any]):
    """Render a chat message with appropriate formatting."""
    with st.chat_message(role):
        if 'text' in content:
            st.markdown(content['text'])

        if 'lean_code' in content and content['lean_code']:
            st.markdown("**Generated Lean Code:**")
            # As of January 2026, react-syntax-highlighter has no support for Lean4
            # See: https://github.com/react-syntax-highlighter/react-syntax-highlighter/issues/587
            st.code(content['lean_code'], language='lean')

        if 'explanation' in content and content['explanation']:
            st.markdown("**Explanation:**")
            st.markdown(content['explanation'])

        if 'diagnostics' in content and content['diagnostics']:
            with st.expander("🔍 Lean Diagnostics"):
                for diag in content['diagnostics']:
                    severity_icon = "❌" if diag['severity'] == 'error' else "ℹ️"
                    st.text(f"{severity_icon} {diag['message']}")

        if 'goals' in content and content['goals']:
            with st.expander("🎯 Proof Goals & Info"):
                for goal in content['goals']:
                    st.text(goal)

def render_sidebar():
    """Render sidebar with configuration options."""
    with st.sidebar:
        st.header("⚙️ Configuration")
        st.markdown("### 📝 Input Mode")
        input_mode = st.radio(
            "Choose input type:",
            ["Natural Language", "Lean Code (with gaps)", "Both"],
            help="Choose how you want to provide input"
        )

        show_infotree = st.checkbox(
            "Show Lean Analysis",
            value=True,
            help="Display Lean diagnostics and goals"
        )

        st.divider()
        st.markdown("### 📂 Recent Projects")

        include_local = st.checkbox(
            "Include local .lean files",
            value=False,
            help="Show local solution files in the project list"
        )

        recent_projects = get_recent_aristotle_projects(include_local=include_local)
        selected_project = None

        if recent_projects:
            selected_project = st.selectbox(
                "Select a project:",
                options=['None'] + recent_projects,
                help="Choose a recent Aristotle project to work with"
            )

            if selected_project != 'None':
                if st.button("📖 Explain This Project"):
                    explain_project(selected_project, show_infotree)
        else:
            st.info("No recent projects found")

        st.divider()
        st.markdown("### About")
        st.markdown(
            "This app integrates:\n"
            "- **Aristotle**: Lean code generation\n"
            "- **OpenAI**: Natural language explanations\n"
            "- **Lean**: Code validation and diagnostics"
        )

        if st.button("Clear Chat History"):
            st.session_state.messages = []
            st.rerun()

    return input_mode, show_infotree, selected_project \
        if selected_project and selected_project != 'None' \
        else None


def get_user_input(input_mode: str) -> tuple[bool, str, Optional[str]]:
    """Get user input based on selected input mode."""
    if input_mode == "Both":
        col1, col2 = st.columns(2)
        with col1:
            user_text = st.text_area(
                "Natural Language Query:",
                placeholder="Describe what you want to prove...",
                height=150
            )
        with col2:
            user_lean = st.text_area(
                "Lean Code (Optional):",
                placeholder="Paste incomplete Lean code here...",
                height=150
            )
        submit_button = st.button("Generate Proof", type="primary")
        return submit_button, user_text, user_lean if user_lean.strip() else None

    if input_mode == "Lean Code (with gaps)":
        user_lean = st.text_area(
            "Enter Lean code (use 'sorry' for gaps):",
            placeholder="theorem example : P → Q := by\n  sorry",
            height=200
        )
        submit_button = st.button("Complete Proof", type="primary")
        return submit_button, "Complete the proof", user_lean if user_lean.strip() else None

    # Natural Language
    user_text = st.text_input(
        "Ask a question or describe what to prove:",
        placeholder="Prove that for all natural numbers n, n + 0 = n"
    )
    submit_button = st.button("Generate", type="primary")
    return submit_button, user_text, None


def process_user_request(user_input: str, lean_context: Optional[str], show_infotree: bool):
    """Process user request and generate response."""
    # Add user message
    st.session_state.messages.append({
        'role': 'user',
        'content': {
            'text': user_input,
            'lean_code': lean_context
        }
    })

    # Show user message
    render_message('user', {'text': user_input, 'lean_code': lean_context})

    # Generate response
    with st.chat_message('assistant'):
        with st.spinner("🏛️ Generating Lean code with Aristotle..."):
            # Determine input type
            input_type = "formal" if lean_context else "informal"

            # Generate Lean code
            result = asyncio.run(generate_lean_with_aristotle(
                user_input,
                input_type=input_type,
                existing_code=lean_context
            ))

            response_content = {}

            if result['success']:
                lean_code = result['code']
                response_content['lean_code'] = lean_code

                st.markdown("**Generated Lean Code:**")
                st.code(lean_code, language='lean')

                # Generate explanation with OpenAI
                generate_and_display_explanation(user_input, lean_code, response_content)

                # InfoTree analysis
                if show_infotree:
                    analyze_with_infotree(result['path'], lean_code, response_content)
            else:
                error_msg = f"❌ Failed to generate code: {result.get('error', 'Unknown error')}"
                response_content['text'] = error_msg
                st.error(error_msg)

            # Add assistant message to history
            st.session_state.messages.append({
                'role': 'assistant',
                'content': response_content
            })


def generate_and_display_explanation(user_input: str, lean_code: str, response_content: dict):
    """Generate and display OpenAI explanation."""
    with st.spinner("💭 Generating explanation with OpenAI..."):
        # Extract conversation history for context
        conv_history: List[ChatCompletionMessageParam] = [
            {
                "role": msg['role'],  # type: ignore
                "content": msg['content'].get('text', '')
            }
            for msg in st.session_state.messages[:-1]
            if 'text' in msg['content']
        ]

        explanation = generate_explanation_with_openai(
            st.session_state.openai_client,
            lean_code,
            user_input,
            conv_history,
            model=st.session_state.selected_model
        )

        response_content['explanation'] = explanation
        st.markdown("**Explanation:**")
        st.markdown(explanation)


def explain_project(project_name: str, show_infotree: bool = True):
    """Explain a recent Aristotle project or local file."""
    try:
        # Check if it's a local file
        if project_name.startswith('[LOCAL] '):
            file_name = project_name.replace('[LOCAL] ', '')
            file_path = Path.cwd() / file_name

            if not file_path.exists():
                st.error(f"File not found: {file_name}")
                return

            lean_code = file_path.read_text(encoding='utf-8')
            original_query = f"Local file: {file_name}"
            # Use the file path for InfoTree analysis
            code_file_path = str(file_path)
        else:
            # Get project from session state
            if 'projects' not in st.session_state or project_name not in st.session_state.projects:
                st.error("Project not found in session state")
                return

            project_data = st.session_state.projects[project_name]
            lean_code = project_data['code']
            original_query = project_data.get('query', 'Unknown query')
            # Use the stored path for InfoTree analysis
            code_file_path = project_data.get('path', '')

        # Add to chat
        st.session_state.messages.append({
            'role': 'user',
            'content': {
                'text': f'Explain the proof for: "{original_query}"'
            }
        })

        # Generate explanation
        with st.spinner("💭 Generating explanation..."):
            explanation = generate_explanation_with_openai(
                st.session_state.openai_client,
                lean_code,
                f"Explain this proof that was generated for: {original_query}",
                None,
                model=st.session_state.selected_model
            )

            # Build response content
            response_content = {
                'lean_code': lean_code,
                'explanation': explanation
            }

            # Add InfoTree analysis if enabled
            if show_infotree and code_file_path and Path(code_file_path).exists():
                analyze_with_infotree(code_file_path, lean_code, response_content)

            # Add response
            st.session_state.messages.append({
                'role': 'assistant',
                'content': response_content
            })

            st.rerun()

    except (KeyError, TypeError) as e:
        st.error(f"Error reading project data: {e}")

def analyze_with_infotree(file_path: str, lean_code: str, response_content: dict):
    """Analyze Lean code with diagnostics."""
    with st.spinner("🔍 Analyzing with Lean..."):
        lean_file = Path(file_path)
        infotree = LeanInfoTree(lean_file)

        # Get diagnostics
        diagnostics = infotree.get_diagnostics()
        response_content['diagnostics'] = diagnostics

        if diagnostics:
            with st.expander("🔍 Lean Diagnostics"):
                for diag in diagnostics:
                    severity_icon = "❌" if diag['severity'] == 'error' else "ℹ️"
                    st.text(f"{severity_icon} {diag['message']}")

        # Get goals/info
        goals = infotree.get_goals(lean_code)
        response_content['goals'] = goals

        if goals:
            with st.expander("🎯 Proof Goals & Info"):
                for goal in goals:
                    st.text(goal)


def main():
    """Main application entry point."""
    initialize_session_state()

    # Header
    st.title("🏛️ Lean Chat with Aristotle")
    st.markdown(
        "Generate Lean proofs from natural language or complete incomplete Lean code. "
        "Powered by **Aristotle** and **OpenAI**."
    )

    # Sidebar configuration
    input_mode, show_infotree, selected_project = render_sidebar()

    # Store selected project in session state
    if 'selected_project' not in st.session_state:
        st.session_state.selected_project = None
    if selected_project:
        st.session_state.selected_project = selected_project

    # Display chat history
    for message in st.session_state.messages:
        render_message(message['role'], message['content'])

    # Chat input area
    submit_button, user_input, lean_context = get_user_input(input_mode)

    # Process user input
    if submit_button and user_input and user_input.strip():
        process_user_request(user_input, lean_context, show_infotree)


if __name__ == "__main__":
    main()
