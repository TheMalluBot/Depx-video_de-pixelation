# V1 Multi-Region Workflow - Enhanced Manual Selection

## Overview
The enhanced V1 workflow now supports **multiple pixelated region selection**, allowing users to decrypt videos with several encrypted areas simultaneously. This is particularly useful for complex videos where multiple windows, screens, or content areas are pixelated independently.

## Key Improvements Over Original V1

### **Original V1 Limitations:**
- ❌ Single region processing only
- ❌ Hardcoded mosaic parameters  
- ❌ No visual region management
- ❌ Manual red pixel marking required
- ❌ No region presets or configuration

### **Enhanced V1 Capabilities:**
- ✅ **Multiple region selection** with interactive drawing
- ✅ **Visual region management** with real-time preview
- ✅ **Automatic mosaic detection** per region
- ✅ **Region configuration** and parameter tuning
- ✅ **Preset saving/loading** for reusable configurations
- ✅ **Debug visualization** with processing feedback

## Workflow Components

### 1. **Main GUI Integration**
- **Algorithm Selection**: Choose between "V2 - Neural Auto-Detection" and "V1 - Multi-Region Manual Selection"
- **Region Button**: "🎯 SELECT REGIONS" appears when V1 is selected
- **Status Updates**: Real-time feedback on region configuration

### 2. **Multi-Region Selector Window**
**Features:**
- **Interactive Drawing**: Click and drag to select pixelated regions
- **Region Management**: Edit, delete, and configure individual regions
- **Visual Preview**: See selected regions overlaid on video frames
- **Preset System**: Save and load region configurations

**Interface Sections:**
- **📹 Frame Selection**: Load video frame for region drawing
- **🎯 Region Selection**: Interactive drawing area with zoom/scroll
- **🔧 Selected Regions**: List and manage configured regions
- **⚙️ Global Settings**: Preset save/load functionality
- **🚀 Actions**: Process regions or export configuration

### 3. **Region Configuration Dialog**
**Per-Region Settings:**
- **Name**: Custom region identifier
- **Geometry**: X/Y position and width/height
- **Mosaic Cell Size**: Auto-detect, preset sizes, or custom
- **Priority**: Processing priority level

### 4. **Enhanced Processing Algorithm**
**Multi-Region Features:**
- **Individual Region Processing**: Each region processed independently
- **Automatic Mosaic Detection**: Per-region cell size and offset detection
- **Parallel Accumulation**: Simultaneous reconstruction of all regions
- **Debug Output**: Visualization of detection and processing steps

## Technical Implementation

### **New Files Added:**

#### **1. `gui/region_selector.py`** - Interactive Region Selection
```python
# Key Classes:
- RegionDrawWidget: Interactive drawing on video frames
- RegionConfigDialog: Per-region configuration interface  
- MultiRegionSelector: Main multi-region management window
```

#### **2. `de-pixelate_gaV-O6NPWrI/v1/multi_region_demosaic.py`** - Enhanced Algorithm
```python
# Key Functions:
- process_multi_region_video(): Main processing pipeline
- detect_mosaic_parameters(): Per-region mosaic detection
- process_region(): Individual region reconstruction
- grow_pixels(): Gap filling algorithm
```

### **Enhanced Main GUI** (`gui/main.py`)
- **Algorithm Selection**: ComboBox for V1/V2 choice
- **Region Integration**: Button and status for multi-region workflow
- **Threaded Processing**: Non-blocking region processing

## User Workflow

### **Step 1: Algorithm Selection**
1. Launch Depixelate application
2. Select "V1 - Multi-Region Manual Selection" from dropdown
3. "🎯 SELECT REGIONS" button becomes available

### **Step 2: Load Video Frame**
1. Click "🎯 SELECT REGIONS" to open Multi-Region Selector
2. Click "🖼️ LOAD FRAME" to select a representative video frame
3. Choose a frame showing all pixelated regions clearly

### **Step 3: Draw Regions**
1. **Click and Drag** on pixelated areas to draw selection rectangles
2. **Minimum Size**: 50x50 pixels required for valid regions
3. **Multiple Regions**: Draw as many regions as needed
4. **Visual Feedback**: Each region gets a unique color and name

### **Step 4: Configure Regions**
1. **Double-click** regions in the list to configure properties
2. **Edit Settings**:
   - Region name and position
   - Mosaic cell size (auto-detect recommended)
   - Processing priority
3. **Save Presets** for reuse on similar videos

### **Step 5: Process Video**
1. Click "🔓 PROCESS REGIONS" in Multi-Region Selector
2. Return to main window and select input video and output directory
3. Click "🔓 INITIATE DECRYPTION" to start processing

### **Step 6: Review Results**
**Output Structure:**
```
output_directory/
├── frames/                 # Extracted video frames
├── windows/               # Individual region windows  
│   ├── Region_1_0001.png
│   ├── Region_2_0001.png
│   └── ...
├── mosaics/               # Mosaic grid visualizations
├── accumulated/           # Final reconstructed results
│   ├── Region_1_final.png
│   ├── Region_2_final.png
│   └── ...
└── debug/                 # Processing debug images
```

## Advanced Features

### **Preset Management**
- **Save Presets**: Export region configurations as JSON
- **Load Presets**: Import previously saved configurations
- **Reusability**: Use same configuration across multiple similar videos

### **Debug Visualization**
- **Grid Overlay**: Shows detected mosaic grid for each region
- **Sampling Points**: Green dots indicate pixel sampling locations
- **Processing Steps**: Visual feedback for each algorithm step

### **Error Handling**
- **Region Validation**: Minimum size and boundary checking
- **Frame Compatibility**: Automatic region adjustment for different frame sizes
- **Processing Recovery**: Graceful handling of individual region failures

## Use Cases

### **1. Multiple Screen Recordings**
- **Scenario**: Video showing multiple computer screens with different pixelated content
- **Solution**: Select each screen as a separate region for independent processing

### **2. Picture-in-Picture Videos**
- **Scenario**: Main video with pixelated insets or overlays
- **Solution**: Configure main area and PIP areas as separate regions

### **3. Gaming Content**
- **Scenario**: Streaming video with pixelated HUD elements and main game area
- **Solution**: Select game area and UI elements as distinct regions

### **4. Multi-Camera Setups**
- **Scenario**: Security camera feeds with multiple pixelated subjects
- **Solution**: Draw regions around each subject for individual processing

## Performance Considerations

### **Processing Time**
- **Linear Scaling**: Each additional region increases processing time
- **Region Size Impact**: Larger regions require more computation
- **Frame Count**: More frames = better quality but longer processing

### **Memory Usage**
- **GPU Acceleration**: CUDA automatically used when available
- **Region Buffering**: Each region maintains its own accumulation buffer
- **Debug Output**: Can be disabled to save disk space

### **Quality Optimization**
- **Region Overlap**: Avoid overlapping regions for best results
- **Cell Size Detection**: Auto-detection generally provides best results
- **Frame Selection**: Choose frames with clear mosaic patterns

## Integration with Main Application

The multi-region V1 workflow is fully integrated into the main Depixelate application:

- **Seamless Switching**: Easy toggle between V1 and V2 algorithms
- **Consistent Theming**: Same cyberpunk visual design
- **Shared Resources**: Uses same FFmpeg engine and processing pipeline
- **Unified Output**: Results saved in standard Depixelate format

This enhanced V1 workflow transforms the original single-region manual process into a powerful multi-region tool suitable for complex video decryption scenarios, while maintaining the precision and control that manual selection provides.