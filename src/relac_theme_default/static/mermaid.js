async function renderMermaidDiagrams() {
    const codeBlocks = document.querySelectorAll(
        'pre > code.language-mermaid'
    );
    if (codeBlocks.length === 0) {
        return;
    }

    const { default: mermaid } = await import(
        'https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.esm.min.mjs'
    );
    mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'strict',
        theme: 'base',
        themeVariables: {
            fontFamily: 'Google Sans, sans-serif',
            fontSize: '14px'
        }
    });

    const nodes = [];
    codeBlocks.forEach((code) => {
        const diagram = document.createElement('pre');
        diagram.className = 'mermaid';
        diagram.textContent = code.textContent || '';
        code.parentElement.replaceWith(diagram);
        nodes.push(diagram);
    });

    await mermaid.run({ nodes });
}

renderMermaidDiagrams();
