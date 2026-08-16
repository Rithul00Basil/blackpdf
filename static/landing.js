/**
 * Inkpress — Premium Landing Page WebGL Background
 * Interactive infinite isometric tech grid that reacts to mouse movement
 */
(function () {
             const canvas = document.getElementById('webgl-bg');
             if (!canvas || typeof THREE === 'undefined') return;

             // We want a sleek, ultra-clean aesthetic matching Inkpress
             const scene = new THREE.Scene();
             scene.fog = new THREE.FogExp2(0x050505, 0.0035);

             // Isometric-ish camera angle
             const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 1, 1000);
             camera.position.set(0, 50, 150);
             camera.lookAt(0, 0, 0);

             const renderer = new THREE.WebGLRenderer({
                          canvas,
                          alpha: true,
                          antialias: true,
                          powerPreference: "high-performance"
             });
             renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
             renderer.setSize(window.innerWidth, window.innerHeight);

             // Group to hold our grid so we can rotate the whole thing
             const gridGroup = new THREE.Group();
             scene.add(gridGroup);

             // Core Colors
             const colorAccent = new THREE.Color(0xff3300); // Inkpress orange
             const colorGrid = new THREE.Color(0x222222);   // Dark grey lines
             const colorNode = new THREE.Color(0x888888);   // Lighter grey nodes

             // 1. Create the base grid floor
             const gridSize = 300;
             const gridDivisions = 30;
             const gridHelper = new THREE.GridHelper(gridSize, gridDivisions, colorAccent, colorGrid);
             gridHelper.position.y = -10;
             gridHelper.material.transparent = true;
             gridHelper.material.opacity = 0.4;
             gridGroup.add(gridHelper);

             // 2. Add floating geometric nodes and connection lines
             const nodes = [];
             const nodeCount = 80;

             // Create a generic geometry for nodes
             const nodeGeo = new THREE.OctahedronGeometry(0.8, 0);
             const nodeMat = new THREE.MeshBasicMaterial({
                          color: colorNode,
                          wireframe: true,
                          transparent: true,
                          opacity: 0.6
             });
             const accentMat = new THREE.MeshBasicMaterial({
                          color: colorAccent,
                          wireframe: false,
                          transparent: true,
                          opacity: 0.8
             });

             for (let i = 0; i < nodeCount; i++) {
                          // Some nodes are solid orange accents
                          const isAccent = Math.random() > 0.85;
                          const mesh = new THREE.Mesh(nodeGeo, isAccent ? accentMat : nodeMat);

                          // Scatter in a cylinder/disc shape
                          const radius = 20 + Math.random() * 80;
                          const theta = Math.random() * Math.PI * 2;
                          const y = -10 + Math.random() * 40;

                          mesh.position.set(
                                       Math.cos(theta) * radius,
                                       y,
                                       Math.sin(theta) * radius
                          );

                          // Random rotation speeds
                          mesh.userData = {
                                       rx: (Math.random() - 0.5) * 0.02,
                                       ry: (Math.random() - 0.5) * 0.02,
                                       rz: (Math.random() - 0.5) * 0.02,
                                       baseY: y,
                                       bobSpeed: 0.5 + Math.random() * 1.5,
                                       bobOffset: Math.random() * Math.PI * 2
                          };

                          // Scale accents slightly smaller
                          if (isAccent) mesh.scale.setScalar(0.6);

                          gridGroup.add(mesh);
                          nodes.push(mesh);
             }

             // 3. Draw lines between close nodes
             const lineMat = new THREE.LineBasicMaterial({
                          color: 0x444444,
                          transparent: true,
                          opacity: 0.2
             });

             // To update lines dynamically requires BufferGeometry tracking.
             // For extreme smoothness, we just link them statically but they move with the group.
             const edgesGeo = new THREE.BufferGeometry();
             const edgePositions = [];

             for (let i = 0; i < nodes.length; i++) {
                          for (let j = i + 1; j < nodes.length; j++) {
                                       const dist = nodes[i].position.distanceTo(nodes[j].position);
                                       if (dist < 25) {
                                                    edgePositions.push(
                                                                 nodes[i].position.x, nodes[i].position.y, nodes[i].position.z,
                                                                 nodes[j].position.x, nodes[j].position.y, nodes[j].position.z
                                                    );
                                       }
                          }
             }

             edgesGeo.setAttribute('position', new THREE.Float32BufferAttribute(edgePositions, 3));
             const lines = new THREE.LineSegments(edgesGeo, lineMat);
             gridGroup.add(lines);

             // Mouse Interaction
             let mouseX = 0;
             let mouseY = 0;
             let targetX = 0;
             let targetY = 0;

             const windowHalfX = window.innerWidth / 2;
             const windowHalfY = window.innerHeight / 2;

             document.addEventListener('mousemove', (e) => {
                          mouseX = (e.clientX - windowHalfX) * 0.0005;
                          mouseY = (e.clientY - windowHalfY) * 0.0005;
             }, { passive: true });

             const clock = new THREE.Clock();

             function animate() {
                          requestAnimationFrame(animate);

                          const delta = clock.getDelta();
                          const time = clock.getElapsedTime();

                          // Smooth camera drift based on mouse
                          targetX = mouseX * 2;
                          targetY = mouseY * 2;

                          camera.position.x += (targetX * 50 - camera.position.x) * 0.02;
                          camera.position.y += (-targetY * 50 + 50 - camera.position.y) * 0.02;
                          camera.lookAt(0, 0, 0);

                          // Rotate the entire structure slowly
                          gridGroup.rotation.y = time * 0.05;
                          gridGroup.rotation.z = Math.sin(time * 0.2) * 0.05; // Gentle rock

                          // Animate individual nodes
                          nodes.forEach(node => {
                                       node.rotation.x += node.userData.rx;
                                       node.rotation.y += node.userData.ry;
                                       node.rotation.z += node.userData.rz;

                                       // Subtle bobbing up and down
                                       node.position.y = node.userData.baseY + Math.sin(time * node.userData.bobSpeed + node.userData.bobOffset) * 2;
                          });

                          // We must update the lines geometry manually if nodes bob
                          const positions = lines.geometry.attributes.position.array;
                          let pIdx = 0;
                          for (let i = 0; i < nodes.length; i++) {
                                       for (let j = i + 1; j < nodes.length; j++) {
                                                    const dist = nodes[i].position.distanceTo(nodes[j].position);
                                                    if (dist < 25) {
                                                                 positions[pIdx++] = nodes[i].position.x;
                                                                 positions[pIdx++] = nodes[i].position.y;
                                                                 positions[pIdx++] = nodes[i].position.z;
                                                                 positions[pIdx++] = nodes[j].position.x;
                                                                 positions[pIdx++] = nodes[j].position.y;
                                                                 positions[pIdx++] = nodes[j].position.z;
                                                    }
                                       }
                          }
                          lines.geometry.attributes.position.needsUpdate = true;

                          renderer.render(scene, camera);
             }

             animate();

             window.addEventListener('resize', () => {
                          camera.aspect = window.innerWidth / window.innerHeight;
                          camera.updateProjectionMatrix();
                          renderer.setSize(window.innerWidth, window.innerHeight);
             }, { passive: true });

})();
