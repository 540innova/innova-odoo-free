/** @odoo-module **/
/**
 * 540 Innova Pro - Offline WebGL 3D CAD Engine
 * Zero external CDN dependencies. Supports:
 * - 360° Orbital Camera + Zoom + Pan + Presets
 * - Parametric 3D Extruded Aluminum/PVC/Wood Frames, Sashes, Multi-Cell Mullions/Transoms
 * - Single & 3-Layer DVH Insulating Glass Units (Outer + Spacer + Inner)
 * - Hardware (Handles, Hinges)
 * - Real-time Kinematic Opening Animation (0% - 100%)
 * - Real-time WebGL Cross-Section Clipping Planes (Horizontal Plan Z & Vertical Longitudinal X)
 * - Realistic Shaded Rendering vs. CAD Technical Wireframe + Metric Grid
 */

function hexToRgbNorm(hex) {
    const clean = (hex || "#1e293b").replace("#", "").trim();
    const full = clean.length === 3
        ? clean.split("").map((c) => c + c).join("")
        : clean.padEnd(6, "0").slice(0, 6);
    const num = parseInt(full, 16) || 0x1e293b;
    return [((num >> 16) & 255) / 255, ((num >> 8) & 255) / 255, (num & 255) / 255];
}

function mat4Identity() {
    return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
}

function mat4Perspective(fovRad, aspect, near, far) {
    const f = 1.0 / Math.tan(fovRad / 2);
    const nf = 1 / (near - far);
    const out = new Float32Array(16);
    out[0] = f / aspect;
    out[5] = f;
    out[10] = (far + near) * nf;
    out[11] = -1;
    out[14] = 2 * far * near * nf;
    return out;
}

function mat4LookAt(eye, target, up) {
    let zx = eye[0] - target[0], zy = eye[1] - target[1], zz = eye[2] - target[2];
    let len = Math.hypot(zx, zy, zz) || 1;
    zx /= len; zy /= len; zz /= len;

    let xx = up[1] * zz - up[2] * zy;
    let xy = up[2] * zx - up[0] * zz;
    let xz = up[0] * zy - up[1] * zx;
    len = Math.hypot(xx, xy, xz) || 1;
    xx /= len; xy /= len; xz /= len;

    const yx = zy * xz - zz * xy;
    const yy = zz * xx - zx * xz;
    const yz = zx * xy - zy * xx;

    const out = mat4Identity();
    out[0] = xx; out[1] = yx; out[2] = zx;
    out[4] = xy; out[5] = yy; out[6] = zy;
    out[8] = xz; out[9] = yz; out[10] = zz;
    out[12] = -(xx * eye[0] + xy * eye[1] + xz * eye[2]);
    out[13] = -(yx * eye[0] + yy * eye[1] + yz * eye[2]);
    out[14] = -(zx * eye[0] + zy * eye[1] + zz * eye[2]);
    return out;
}

function mat4Multiply(a, b) {
    const out = new Float32Array(16);
    for (let i = 0; i < 4; i++) {
        const ai0 = a[i], ai1 = a[i + 4], ai2 = a[i + 8], ai3 = a[i + 12];
        out[i] = ai0 * b[0] + ai1 * b[1] + ai2 * b[2] + ai3 * b[3];
        out[i + 4] = ai0 * b[4] + ai1 * b[5] + ai2 * b[6] + ai3 * b[7];
        out[i + 8] = ai0 * b[8] + ai1 * b[9] + ai2 * b[10] + ai3 * b[11];
        out[i + 12] = ai0 * b[12] + ai1 * b[13] + ai2 * b[14] + ai3 * b[15];
    }
    return out;
}

function mat4Transform(tx, ty, tz, rx, ry, rz, px, py, pz) {
    // Translate to pivot -> rotate Z, Y, X -> translate back + world offset
    const cx = Math.cos(rx), sx = Math.sin(rx);
    const cy = Math.cos(ry), sy = Math.sin(ry);
    const cz = Math.cos(rz), sz = Math.sin(rz);

    const r00 = cy * cz;
    const r01 = cz * sx * sy - cx * sz;
    const r02 = cx * cz * sy + sx * sz;
    const r10 = cy * sz;
    const r11 = cx * cz + sx * sy * sz;
    const r12 = -cz * sx + cx * sy * sz;
    const r20 = -sy;
    const r21 = cy * sx;
    const r22 = cx * cy;

    const out = mat4Identity();
    out[0] = r00; out[1] = r10; out[2] = r20;
    out[4] = r01; out[5] = r11; out[6] = r21;
    out[8] = r02; out[9] = r12; out[10] = r22;

    const dx = -px, dy = -py, dz = -pz;
    out[12] = r00 * dx + r01 * dy + r02 * dz + px + tx;
    out[13] = r10 * dx + r11 * dy + r12 * dz + py + ty;
    out[14] = r20 * dx + r21 * dy + r22 * dz + pz + tz;
    return out;
}

function buildBoxGeometry(x0, y0, z0, x1, y1, z1) {
    const p = [
        // Front (+Z)
        [x0, y0, z1, 0, 0, 1], [x1, y0, z1, 0, 0, 1], [x1, y1, z1, 0, 0, 1],
        [x0, y0, z1, 0, 0, 1], [x1, y1, z1, 0, 0, 1], [x0, y1, z1, 0, 0, 1],
        // Back (-Z)
        [x1, y0, z0, 0, 0, -1], [x0, y0, z0, 0, 0, -1], [x0, y1, z0, 0, 0, -1],
        [x1, y0, z0, 0, 0, -1], [x0, y1, z0, 0, 0, -1], [x1, y1, z0, 0, 0, -1],
        // Left (-X)
        [x0, y0, z0, -1, 0, 0], [x0, y0, z1, -1, 0, 0], [x0, y1, z1, -1, 0, 0],
        [x0, y0, z0, -1, 0, 0], [x0, y1, z1, -1, 0, 0], [x0, y1, z0, -1, 0, 0],
        // Right (+X)
        [x1, y0, z1, 1, 0, 0], [x1, y0, z0, 1, 0, 0], [x1, y1, z0, 1, 0, 0],
        [x1, y0, z1, 1, 0, 0], [x1, y1, z0, 1, 0, 0], [x1, y1, z1, 1, 0, 0],
        // Top (+Y)
        [x0, y1, z1, 0, 1, 0], [x1, y1, z1, 0, 1, 0], [x1, y1, z0, 0, 1, 0],
        [x0, y1, z1, 0, 1, 0], [x1, y1, z0, 0, 1, 0], [x0, y1, z0, 0, 1, 0],
        // Bottom (-Y)
        [x0, y0, z0, 0, -1, 0], [x1, y0, z0, 0, -1, 0], [x1, y0, z1, 0, -1, 0],
        [x0, y0, z0, 0, -1, 0], [x1, y0, z1, 0, -1, 0], [x0, y0, z1, 0, -1, 0],
    ];
    const verts = new Float32Array(p.length * 6);
    for (let i = 0; i < p.length; i++) {
        verts.set(p[i], i * 6);
    }
    const edges = new Float32Array([
        x0,y0,z0, x1,y0,z0,  x1,y0,z0, x1,y1,z0,  x1,y1,z0, x0,y1,z0,  x0,y1,z0, x0,y0,z0,
        x0,y0,z1, x1,y0,z1,  x1,y0,z1, x1,y1,z1,  x1,y1,z1, x0,y1,z1,  x0,y1,z1, x0,y0,z1,
        x0,y0,z0, x0,y0,z1,  x1,y0,z0, x1,y0,z1,  x1,y1,z0, x1,y1,z1,  x0,y1,z0, x0,y1,z1,
    ]);
    return { verts, edges };
}

export class InnovaCad3DEngine {
    constructor(canvas) {
        this.canvas = canvas;
        this.gl = canvas.getContext("webgl", {
            antialias: true,
            preserveDrawingBuffer: true,
            alpha: true,
        });
        if (!this.gl) {
            throw new Error("WebGL no está disponible en este navegador.");
        }

        // Camera orbital state (angles in radians, target in meters)
        this.yaw = 0.52;
        this.pitch = 0.24;
        this.distance = 2.6;
        this.target = [0, 0, 0];

        // Interactive engineering state
        this.openRatio = 0.0;       // 0.0 to 1.0
        this.isAnimating = false;
        this.animDir = 1;
        this.clipMode = "none";     // 'none' | 'horizontal_x' | 'vertical_y'
        this.clipRatio = 0.5;       // 0.05 to 0.95
        this.wireframeMode = false;

        this.modelData = null;
        this.meshes = [];
        this.gridBuffer = null;
        this.gridCount = 0;
        this._rafId = null;
        this._disposed = false;

        this._initShaders();
        this._buildMetricGrid();
        this._startRenderLoop();
    }

    _initShaders() {
        const gl = this.gl;
        const vsSrc = `
            attribute vec3 aPos;
            attribute vec3 aNorm;
            uniform mat4 uProj;
            uniform mat4 uView;
            uniform mat4 uModel;
            varying vec3 vNormal;
            varying vec3 vWorldPos;
            void main() {
                vec4 wp = uModel * vec4(aPos, 1.0);
                vWorldPos = wp.xyz;
                vNormal = mat3(uModel) * aNorm;
                gl_Position = uProj * uView * wp;
            }
        `;
        const fsSrc = `
            precision mediump float;
            varying vec3 vNormal;
            varying vec3 vWorldPos;
            uniform vec4 uColor;
            uniform int uClipMode;
            uniform float uClipVal;
            uniform bool uIsLine;
            void main() {
                if (uClipMode == 1 && vWorldPos.y > uClipVal) discard;
                if (uClipMode == 2 && vWorldPos.x > uClipVal) discard;
                if (uIsLine) {
                    gl_FragColor = uColor;
                    return;
                }
                vec3 n = normalize(vNormal);
                vec3 light1 = normalize(vec3(0.55, 0.85, 0.75));
                vec3 light2 = normalize(vec3(-0.6, -0.3, -0.5));
                float diff = max(dot(n, light1), 0.0) * 0.72 + max(dot(n, light2), 0.0) * 0.25 + 0.30;
                gl_FragColor = vec4(uColor.rgb * diff, uColor.a);
            }
        `;
        const compile = (type, src) => {
            const sh = gl.createShader(type);
            gl.shaderSource(sh, src);
            gl.compileShader(sh);
            return sh;
        };
        const prog = gl.createProgram();
        gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSrc));
        gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSrc));
        gl.linkProgram(prog);
        gl.useProgram(prog);
        this.prog = prog;

        this.loc = {
            aPos: gl.getAttribLocation(prog, "aPos"),
            aNorm: gl.getAttribLocation(prog, "aNorm"),
            uProj: gl.getUniformLocation(prog, "uProj"),
            uView: gl.getUniformLocation(prog, "uView"),
            uModel: gl.getUniformLocation(prog, "uModel"),
            uColor: gl.getUniformLocation(prog, "uColor"),
            uClipMode: gl.getUniformLocation(prog, "uClipMode"),
            uClipVal: gl.getUniformLocation(prog, "uClipVal"),
            uIsLine: gl.getUniformLocation(prog, "uIsLine"),
        };
    }

    _buildMetricGrid() {
        const gl = this.gl;
        const lines = [];
        const half = 2.0;
        const step = 0.25; // 250 mm grid lines
        for (let v = -half; v <= half + 1e-4; v += step) {
            lines.push(v, 0, -half, v, 0, half);
            lines.push(-half, 0, v, half, 0, v);
        }
        const arr = new Float32Array(lines);
        this.gridBuffer = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, this.gridBuffer);
        gl.bufferData(gl.ARRAY_BUFFER, arr, gl.STATIC_DRAW);
        this.gridCount = arr.length / 3;
    }

    _addBoxMesh(x0, y0, z0, x1, y1, z1, rgba, animSpec = null) {
        const gl = this.gl;
        const { verts, edges } = buildBoxGeometry(x0, y0, z0, x1, y1, z1);
        const vbo = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
        gl.bufferData(gl.ARRAY_BUFFER, verts, gl.STATIC_DRAW);

        const ebo = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, ebo);
        gl.bufferData(gl.ARRAY_BUFFER, edges, gl.STATIC_DRAW);

        this.meshes.push({
            vbo,
            ebo,
            vertCount: verts.length / 6,
            edgeCount: edges.length / 3,
            color: rgba,
            animSpec,
        });
    }

    loadGeometry(geom) {
        const gl = this.gl;
        for (const m of this.meshes) {
            gl.deleteBuffer(m.vbo);
            gl.deleteBuffer(m.ebo);
        }
        this.meshes = [];
        this.modelData = geom || {};

        const scale = 0.001; // mm -> meters
        const W = (geom.width_mm || 1200) * scale;
        const H = (geom.height_mm || 1200) * scale;
        const ft = (geom.frame_thickness_mm || 45) * scale;
        const depth = (geom.profile_depth_mm || 75) * scale;
        const overlap = (geom.overlap_mm || 25) * scale;

        const [cr, cg, cb] = hexToRgbNorm(geom.color_hex);
        const frameCol = [cr, cg, cb, 1.0];
        const sashCol = [Math.min(1, cr * 1.15 + 0.04), Math.min(1, cg * 1.15 + 0.04), Math.min(1, cb * 1.15 + 0.04), 1.0];
        const trimCol = [cr * 0.85, cg * 0.85, cb * 0.85, 1.0];
        const glassCol = [0.68, 0.89, 0.98, 0.42];
        const spacerCol = [0.78, 0.82, 0.86, 0.95];
        const hwCol = [0.85, 0.87, 0.90, 1.0];

        const x0 = -W / 2;
        const y0 = 0;
        const z0 = -depth / 2;

        // 1. Subframe / Trim if active
        if (geom.has_subframe) {
            const sf = 0.015;
            this._addBoxMesh(x0 - sf, y0, z0 - 0.005, x0, y0 + H + sf, z0 + depth + 0.005, [0.55, 0.58, 0.62, 1.0]);
            this._addBoxMesh(x0 + W, y0, z0 - 0.005, x0 + W + sf, y0 + H + sf, z0 + depth + 0.005, [0.55, 0.58, 0.62, 1.0]);
            this._addBoxMesh(x0 - sf, y0 + H, z0 - 0.005, x0 + W + sf, y0 + H + sf, z0 + depth + 0.005, [0.55, 0.58, 0.62, 1.0]);
        }
        if (geom.has_trim) {
            const tw = 0.032;
            const tt = 0.008;
            this._addBoxMesh(x0 - tw, y0, z0 + depth, x0, y0 + H + tw, z0 + depth + tt, trimCol);
            this._addBoxMesh(x0 + W, y0, z0 + depth, x0 + W + tw, y0 + H + tw, z0 + depth + tt, trimCol);
            this._addBoxMesh(x0 - tw, y0 + H, z0 + depth, x0 + W + tw, y0 + H + tw, z0 + depth + tt, trimCol);
        }

        // 2. Outer Perimeter Frame (Left Jamb, Right Jamb, Top Head, Optional Bottom Sill)
        this._addBoxMesh(x0, y0, z0, x0 + ft, y0 + H, z0 + depth, frameCol);
        this._addBoxMesh(x0 + W - ft, y0, z0, x0 + W, y0 + H, z0 + depth, frameCol);
        this._addBoxMesh(x0 + ft, y0 + H - ft, z0, x0 + W - ft, y0 + H, z0 + depth, frameCol);
        if (geom.has_bottom_threshold !== false) {
            this._addBoxMesh(x0 + ft, y0, z0, x0 + W - ft, y0 + ft, z0 + depth, frameCol);
        }

        const innerX0 = x0 + ft;
        const innerY0 = geom.has_bottom_threshold !== false ? y0 + ft : y0 + 0.008;
        const innerW = Math.max(0.1, W - 2 * ft);
        const innerH = Math.max(0.1, (y0 + H - ft) - innerY0);

        // 3. Render Cells & Sashes
        const cells = (geom.cells && geom.cells.length) ? geom.cells : [{
            x: 0, y: 0, w: geom.width_mm || 1200, h: geom.height_mm || 1200,
            opening_type: "fijo", opening_dir: "none", leaf_count: 1, is_dvh: false,
        }];

        const scaleX = innerW / ((geom.width_mm || 1200) * scale);
        const scaleY = innerH / ((geom.height_mm || 1200) * scale);

        for (const c of cells) {
            const cx = innerX0 + (c.x * scale) * scaleX;
            const cy = innerY0 + (c.y * scale) * scaleY;
            const cw = (c.w * scale) * scaleX;
            const ch = (c.h * scale) * scaleY;

            // Internal mullion/transom separator if not on outer boundary
            if (c.x > 1) {
                this._addBoxMesh(cx - ft * 0.4, cy, z0 + 0.004, cx + ft * 0.4, cy + ch, z0 + depth - 0.004, frameCol);
            }
            if (c.y > 1) {
                this._addBoxMesh(cx, cy - ft * 0.4, z0 + 0.004, cx + cw, cy + ft * 0.4, z0 + depth - 0.004, frameCol);
            }

            if (c.opening_type === "blind") {
                this._addBoxMesh(cx + 0.004, cy + 0.004, -0.012, cx + cw - 0.004, cy + ch - 0.004, 0.012, frameCol);
                continue;
            }

            if (c.opening_type === "fijo") {
                this._buildGlassPane(cx + 0.006, cy + 0.006, cx + cw - 0.006, cy + ch - 0.006, 0, c, glassCol, spacerCol, null);
                continue;
            }

            const nLeaves = Math.max(1, c.leaf_count || 1);
            const sashT = ft * 0.85;
            const sashD = depth * 0.42;

            for (let li = 0; li < nLeaves; li++) {
                let lx0, lx1, ly0, ly1, lzCenter;
                let animSpec = null;

                if (c.opening_type === "guillotina") {
                    const leafH = (ch + overlap) / 2;
                    lx0 = cx + 0.004;
                    lx1 = cx + cw - 0.004;
                    ly0 = li === 0 ? cy + ch - leafH : cy + 0.004;
                    ly1 = ly0 + leafH;
                    lzCenter = li === 0 ? -sashD * 0.55 : sashD * 0.55;
                    if (li === 1 || c.opening_dir === "both") {
                        const slideDist = (ch - leafH) * 0.85 * (li === 1 ? 1 : -0.6);
                        animSpec = { type: "slide_y", maxDelta: slideDist };
                    }
                } else if (c.opening_type === "corrediza") {
                    const leafW = nLeaves > 1 ? (cw + overlap * (nLeaves - 1)) / nLeaves : cw;
                    lx0 = cx + li * (leafW - overlap);
                    lx1 = lx0 + leafW;
                    ly0 = cy + 0.004;
                    ly1 = cy + ch - 0.004;
                    lzCenter = (li % 2 === 0) ? -sashD * 0.55 : sashD * 0.55;

                    let moveDir = 0;
                    if ((c.opening_dir === "slide_right" || c.opening_dir === "right") && li === nLeaves - 1) moveDir = -1;
                    else if ((c.opening_dir === "slide_left" || c.opening_dir === "left") && li === 0) moveDir = 1;
                    else if (c.opening_dir === "slide_center" && nLeaves >= 4) {
                        if (li === 1) moveDir = -1;
                        if (li === 2) moveDir = 1;
                    } else if (c.opening_dir === "slide_all" || c.opening_dir === "both" || c.opening_dir === "none") {
                        moveDir = (li % 2 === 0) ? 1 : -1;
                    }
                    if (moveDir !== 0) {
                        animSpec = { type: "slide_x", maxDelta: moveDir * (leafW * 0.82) };
                    }
                } else {
                    // Hinged (batiente) or Projecting (proyectante)
                    const leafW = cw / nLeaves;
                    lx0 = cx + li * leafW + 0.003;
                    lx1 = cx + (li + 1) * leafW - 0.003;
                    ly0 = cy + 0.003;
                    ly1 = cy + ch - 0.003;
                    lzCenter = 0;

                    if (c.opening_type === "proyectante") {
                        const isTop = c.opening_dir !== "bottom";
                        animSpec = {
                            type: "hinge_x",
                            pivot: [0, isTop ? ly1 : ly0, z0 + depth],
                            maxAngle: isTop ? -0.58 : 0.58,
                        };
                    } else {
                        const openLeft = (c.opening_dir === "left") || (c.opening_dir === "both" && li === 0);
                        animSpec = {
                            type: "hinge_y",
                            pivot: [openLeft ? lx0 : lx1, 0, z0 + depth],
                            maxAngle: openLeft ? -1.15 : 1.15,
                        };
                    }
                }

                // Sash 4 profiles
                const sz0 = lzCenter - sashD / 2;
                const sz1 = lzCenter + sashD / 2;
                this._addBoxMesh(lx0, ly0, sz0, lx0 + sashT, ly1, sz1, sashCol, animSpec);
                this._addBoxMesh(lx1 - sashT, ly0, sz0, lx1, ly1, sz1, sashCol, animSpec);
                this._addBoxMesh(lx0 + sashT, ly1 - sashT, sz0, lx1 - sashT, ly1, sz1, sashCol, animSpec);
                this._addBoxMesh(lx0 + sashT, ly0, sz0, lx1 - sashT, ly0 + sashT, sz1, sashCol, animSpec);

                // Glass (Single or 3-Layer DVH)
                this._buildGlassPane(
                    lx0 + sashT, ly0 + sashT, lx1 - sashT, ly1 - sashT,
                    lzCenter, c, glassCol, spacerCol, animSpec
                );

                // Hardware Handle on active leaf
                const hy = (ly0 + ly1) * 0.5;
                const hx = (c.opening_dir === "left" || li === 0) ? lx1 - sashT * 0.5 : lx0 + sashT * 0.5;
                this._addBoxMesh(hx - 0.012, hy - 0.055, sz1, hx + 0.012, hy + 0.055, sz1 + 0.022, hwCol, animSpec);
                this._addBoxMesh(hx - 0.008, hy - 0.095, sz1 + 0.022, hx + 0.008, hy + 0.015, sz1 + 0.036, hwCol, animSpec);
            }
        }

        this.target = [0, H * 0.5, 0];
        this.distance = Math.max(1.4, Math.max(W, H) * 1.65);
    }

    _buildGlassPane(gx0, gy0, gx1, gy1, zCenter, cellSpec, glassCol, spacerCol, animSpec) {
        if (gx1 <= gx0 || gy1 <= gy0) return;
        if (cellSpec.is_dvh) {
            const tOut = Math.max(0.004, (cellSpec.glass_out_mm || 6) * 0.001);
            const tGap = Math.max(0.008, (cellSpec.glass_gap_mm || 12) * 0.001);
            const tIn = Math.max(0.004, (cellSpec.glass_in_mm || 6) * 0.001);
            const halfTot = (tOut + tGap + tIn) / 2;

            // Outer glass pane
            this._addBoxMesh(gx0, gy0, zCenter + halfTot - tOut, gx1, gy1, zCenter + halfTot, glassCol, animSpec);
            // Perimeter aluminum spacer bar inside air cavity
            const spW = 0.012;
            const spZ0 = zCenter - tGap / 2;
            const spZ1 = zCenter + tGap / 2;
            this._addBoxMesh(gx0, gy0, spZ0, gx1, gy0 + spW, spZ1, spacerCol, animSpec);
            this._addBoxMesh(gx0, gy1 - spW, spZ0, gx1, gy1, spZ1, spacerCol, animSpec);
            this._addBoxMesh(gx0, gy0 + spW, spZ0, gx0 + spW, gy1 - spW, spZ1, spacerCol, animSpec);
            this._addBoxMesh(gx1 - spW, gy0 + spW, spZ0, gx1, gy1 - spW, spZ1, spacerCol, animSpec);
            // Inner glass pane
            this._addBoxMesh(gx0, gy0, zCenter - halfTot, gx1, gy1, zCenter - halfTot + tIn, glassCol, animSpec);
        } else {
            const tSingle = Math.max(0.004, (cellSpec.glass_out_mm || 6) * 0.001);
            this._addBoxMesh(gx0, gy0, zCenter - tSingle / 2, gx1, gy1, zCenter + tSingle / 2, glassCol, animSpec);
        }
    }

    setCameraPreset(preset) {
        if (preset === "front") {
            this.yaw = 0.0;
            this.pitch = 0.02;
        } else if (preset === "interior") {
            this.yaw = Math.PI + 0.35;
            this.pitch = 0.20;
        } else if (preset === "top") {
            this.yaw = 0.0;
            this.pitch = 1.48;
        } else if (preset === "side") {
            this.yaw = Math.PI / 2;
            this.pitch = 0.08;
        } else {
            // Default 3D exterior perspective
            this.yaw = 0.52;
            this.pitch = 0.24;
        }
    }

    _computeModelMatrix(animSpec) {
        if (!animSpec || this.openRatio <= 0.0001) {
            return mat4Identity();
        }
        const r = this.openRatio;
        if (animSpec.type === "slide_x") {
            return mat4Transform(animSpec.maxDelta * r, 0, 0, 0, 0, 0, 0, 0, 0);
        }
        if (animSpec.type === "slide_y") {
            return mat4Transform(0, animSpec.maxDelta * r, 0, 0, 0, 0, 0, 0, 0);
        }
        if (animSpec.type === "hinge_y") {
            const [px, py, pz] = animSpec.pivot;
            return mat4Transform(0, 0, 0, 0, animSpec.maxAngle * r, 0, px, py, pz);
        }
        if (animSpec.type === "hinge_x") {
            const [px, py, pz] = animSpec.pivot;
            return mat4Transform(0, 0, 0, animSpec.maxAngle * r, 0, 0, px, py, pz);
        }
        return mat4Identity();
    }

    _startRenderLoop() {
        const tick = () => {
            if (this._disposed) return;
            if (this.isAnimating) {
                this.openRatio += 0.014 * this.animDir;
                if (this.openRatio >= 1.0) {
                    this.openRatio = 1.0;
                    this.animDir = -1;
                } else if (this.openRatio <= 0.0) {
                    this.openRatio = 0.0;
                    this.animDir = 1;
                }
            }
            this.renderFrame();
            this._rafId = window.requestAnimationFrame(tick);
        };
        this._rafId = window.requestAnimationFrame(tick);
    }

    renderFrame() {
        const gl = this.gl;
        const c = this.canvas;
        const dpr = window.devicePixelRatio || 1;
        const w = Math.max(300, Math.floor(c.clientWidth * dpr));
        const h = Math.max(240, Math.floor(c.clientHeight * dpr));
        if (c.width !== w || c.height !== h) {
            c.width = w;
            c.height = h;
        }
        gl.viewport(0, 0, w, h);
        gl.clearColor(0.95, 0.97, 0.99, 1.0);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        gl.enable(gl.DEPTH_TEST);
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);

        const cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
        const cy = Math.cos(this.yaw), sy = Math.sin(this.yaw);
        const eye = [
            this.target[0] + this.distance * cp * sy,
            this.target[1] + this.distance * sp,
            this.target[2] + this.distance * cp * cy,
        ];

        const proj = mat4Perspective(0.65, w / h, 0.05, 50.0);
        const view = mat4LookAt(eye, this.target, [0, 1, 0]);
        gl.uniformMatrix4fv(this.loc.uProj, false, proj);
        gl.uniformMatrix4fv(this.loc.uView, false, view);

        // Clipping plane setup
        let clipInt = 0;
        let clipVal = 999.0;
        if (this.modelData) {
            const W = (this.modelData.width_mm || 1200) * 0.001;
            const H = (this.modelData.height_mm || 1200) * 0.001;
            if (this.clipMode === "horizontal_x") {
                clipInt = 1;
                clipVal = H * this.clipRatio;
            } else if (this.clipMode === "vertical_y") {
                clipInt = 2;
                clipVal = -W / 2 + W * this.clipRatio;
            }
        }
        gl.uniform1i(this.loc.uClipMode, clipInt);
        gl.uniform1f(this.loc.uClipVal, clipVal);

        // Draw Metric Floor Grid
        gl.uniformMatrix4fv(this.loc.uModel, false, mat4Identity());
        gl.uniform1i(this.loc.uIsLine, 1);
        gl.uniform4f(this.loc.uColor, 0.80, 0.85, 0.91, 0.75);
        gl.bindBuffer(gl.ARRAY_BUFFER, this.gridBuffer);
        gl.enableVertexAttribArray(this.loc.aPos);
        gl.vertexAttribPointer(this.loc.aPos, 3, gl.FLOAT, false, 0, 0);
        gl.disableVertexAttribArray(this.loc.aNorm);
        gl.drawArrays(gl.LINES, 0, this.gridCount);

        // Draw Solid Meshes (opaque first, then translucent glass)
        const opaque = this.meshes.filter((m) => m.color[3] >= 0.95);
        const translucent = this.meshes.filter((m) => m.color[3] < 0.95);

        const drawMeshList = (list, isGlass) => {
            for (const m of list) {
                const modMat = this._computeModelMatrix(m.animSpec);
                gl.uniformMatrix4fv(this.loc.uModel, false, modMat);

                if (!this.wireframeMode) {
                    gl.uniform1i(this.loc.uIsLine, 0);
                    gl.uniform4fv(this.loc.uColor, m.color);
                    gl.bindBuffer(gl.ARRAY_BUFFER, m.vbo);
                    gl.enableVertexAttribArray(this.loc.aPos);
                    gl.vertexAttribPointer(this.loc.aPos, 3, gl.FLOAT, false, 24, 0);
                    gl.enableVertexAttribArray(this.loc.aNorm);
                    gl.vertexAttribPointer(this.loc.aNorm, 3, gl.FLOAT, false, 24, 12);
                    gl.drawArrays(gl.TRIANGLES, 0, m.vertCount);
                }

                // CAD Edge Outlines
                gl.uniform1i(this.loc.uIsLine, 1);
                if (this.wireframeMode) {
                    gl.uniform4f(this.loc.uColor, 0.06, 0.25, 0.55, 0.95);
                } else {
                    gl.uniform4f(this.loc.uColor, 0.08, 0.12, 0.18, isGlass ? 0.45 : 0.65);
                }
                gl.bindBuffer(gl.ARRAY_BUFFER, m.ebo);
                gl.enableVertexAttribArray(this.loc.aPos);
                gl.vertexAttribPointer(this.loc.aPos, 3, gl.FLOAT, false, 0, 0);
                gl.disableVertexAttribArray(this.loc.aNorm);
                gl.drawArrays(gl.LINES, 0, m.edgeCount);
            }
        };

        drawMeshList(opaque, false);
        gl.depthMask(false);
        drawMeshList(translucent, true);
        gl.depthMask(true);
    }

    capturePngDataUrl() {
        this.renderFrame();
        return this.canvas.toDataURL("image/png");
    }

    dispose() {
        this._disposed = true;
        if (this._rafId) {
            window.cancelAnimationFrame(this._rafId);
        }
        const gl = this.gl;
        if (gl) {
            for (const m of this.meshes) {
                gl.deleteBuffer(m.vbo);
                gl.deleteBuffer(m.ebo);
            }
            if (this.gridBuffer) {
                gl.deleteBuffer(this.gridBuffer);
            }
        }
    }
}
