# utils/seismic_functions.py
import numpy as np
import matplotlib.pyplot as plt
import segyio
from sklearn.linear_model import LinearRegression

# utils/seismic_functions.py
import segyio
import numpy as np

import segyio
import numpy as np

def openSegy3D(filename):
    """
    Open 3D seismic volume in SEGY/SGY format
    Auto-detect inline/crossline and return cube

    Returns:
        cube.data : 3D numpy array [inline, xline, time]
        cube.inlines : list of inlines
        cube.crosslines : list of crosslines
        cube.twt : list of times (ms)
        cube.sample_rate : sample rate in ms
    """
    try:
        f = segyio.open(filename, "r", ignore_geometry=True)
        f.mmap()

        n_traces = f.tracecount
        twt = f.samples
        sample_rate = segyio.tools.dt(f) / 1000.0

        # Ambil header inline/xline dari setiap trace
        inlines = np.array([f.header[i].iline for i in range(n_traces)])
        xlines = np.array([f.header[i].xline for i in range(n_traces)])

        inlines_unique = np.unique(inlines)
        xlines_unique = np.unique(xlines)

        ni = len(inlines_unique)
        nx = len(xlines_unique)
        nt = len(twt)

        # Buat cube kosong
        data = np.zeros((ni, nx, nt), dtype=np.float32)

        # Mapping inline/xline ke index
        inline_map = {val: idx for idx, val in enumerate(inlines_unique)}
        xline_map = {val: idx for idx, val in enumerate(xlines_unique)}

        # Isi cube
        for i in range(n_traces):
            il = inline_map[inlines[i]]
            xl = xline_map[xlines[i]]
            data[il, xl, :] = f.trace[i]

        # Rotation (optional)
        try:
            rot, cdpx, cdpy = segyio.tools.rotation(f, line="fast")
            print(f"Survey rotation: {rot:.2f} deg")
        except:
            print("Survey rotation not recognized")

        f.close()

        print("Successfully read SEGY")
        print(f"Inline range: {inlines_unique[0]} - {inlines_unique[-1]}")
        print(f"Crossline range: {xlines_unique[0]} - {xlines_unique[-1]}")
        print(f"TWT range: {twt[0]} - {twt[-1]}")
        print(f"Sample rate: {sample_rate} ms")

        # Return cube with attribute access
        class AttrDict(dict):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.__dict__ = self

        cube = AttrDict({
            "data": data,
            "inlines": inlines_unique,
            "crosslines": xlines_unique,
            "twt": twt,
            "sample_rate": sample_rate
        })

        return cube

    except Exception as e:
        print(f"Cannot read SEGY file: {e}")
        return None



# ----------------------------
# Slice cube (2D inline/xline/timeslice) - flexible
# ----------------------------
def sliceCube(cube, type='il', inline_loc=None, xline_loc=None, timeslice_loc=None,
              display=False, cmap='gray', figsize=(10,5), vmin=None, vmax=None):
    """
    Slice a seismic cube in inline (il), crossline (xl), or timeslice (ts).
    If requested loc is not in cube headers, pick the nearest available.
    """
    data = cube.data
    inlines = cube.inlines
    xlines = cube.crosslines
    twt = cube.twt

    if type=='il':
        if inline_loc is None:
            idx = 0
        else:
            idx = (np.abs(inlines - inline_loc)).argmin()
        slice2d = data[idx,:,:]

    elif type=='xl':
        if xline_loc is None:
            idx = 0
        else:
            idx = (np.abs(xlines - xline_loc)).argmin()
        slice2d = data[:,idx,:]

    elif type=='ts':
        if timeslice_loc is None:
            idx = 0
        else:
            idx = (np.abs(twt - timeslice_loc)).argmin()
        slice2d = data[:,:,idx]

    else:
        raise ValueError("type must be 'il', 'xl', or 'ts'")

    if display:
        import matplotlib.pyplot as plt
        plt.figure(figsize=figsize)
        plt.imshow(slice2d.T, cmap=cmap, aspect='auto', origin='lower', vmin=vmin, vmax=vmax)
        plt.xlabel('Crossline' if type=='il' else 'Inline' if type=='xl' else 'X')
        plt.ylabel('Time Sample')
        plt.title(f"{type.upper()} Slice at " +
                  f"{inline_loc if type=='il' else xline_loc if type=='xl' else timeslice_loc}")
        plt.colorbar()
        plt.show()

    return slice2d


# ----------------------------
# Fluid factor calculation
# ----------------------------
def sliceFluidFactor(near_cube, far_cube, type='il', inline_loc=None,
                     xline_loc=None, timeslice_loc=None, crossplot=False):
    # ------------------------
    # Get slices
    # ------------------------
    sliceNear = sliceCube(near_cube, type, inline_loc, xline_loc, timeslice_loc)
    sliceFar  = sliceCube(far_cube, type, inline_loc, xline_loc, timeslice_loc)

    near_data = sliceNear.flatten()
    diff = sliceFar.flatten() - near_data

    # ------------------------
    # Linear regression (diff = coef * near)
    # ------------------------
    lr = LinearRegression(fit_intercept=False)
    lr.fit(near_data.reshape(-1,1), diff.reshape(-1,1))
    coef = lr.coef_[0][0]

    # ------------------------
    # Plot if requested
    # ------------------------
    if crossplot:
        plt.figure(figsize=(6,6))
        plt.scatter(near_data, diff, alpha=0.5)
        xvals = np.linspace(near_data.min(), near_data.max(), 50)
        plt.plot(xvals, coef*xvals, color='red', label=f'coef: {coef:.3f}')
        plt.xlabel("Near")
        plt.ylabel("Far - Near")
        plt.legend()
        plt.show()
        return coef

    # ------------------------
    # Compute fluid factor
    # ------------------------
    FF = (sliceFar - sliceNear) - coef*sliceNear
    return FF
