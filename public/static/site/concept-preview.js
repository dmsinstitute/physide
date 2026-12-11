const button = document.querySelector("#inspect");
  const viewer = document.querySelector("#viewer");
  const render = document.querySelector("#render");
  button.addEventListener("click", () => {
    const inspecting = viewer.hidden;
    if (inspecting && !viewer.hasAttribute("src")) viewer.setAttribute("src", "./quadcopter.glb");
    viewer.hidden = !inspecting;
    render.hidden = inspecting;
    button.setAttribute("aria-pressed", String(inspecting));
    button.textContent = inspecting ? "Show studio render" : "Inspect in 3D";
  });
