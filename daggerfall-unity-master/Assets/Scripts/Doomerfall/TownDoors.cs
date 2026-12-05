// Doomerfall: a town building's street doors from the map data alone (as RMBLayout.AddModels places models and
// GetStaticDoors their doors), since Daggerfall's town scene is inert under Doom and may hold no door lists.
// Shared by Find NPC (which points at a building) and the townspeople's schedules (who walk in and out through it).

using System.Collections.Generic;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop.Utility;
using UnityEngine;

namespace DaggerfallWorkshop.Game.Doomerfall
{
    internal static class TownDoors
    {
        internal struct Door
        {
            public Vector3 position;    // block-local, Unity units
            public Vector3 normal;      // block-local, pointing away from the building
        }

        // Every Building door of a block's building record, in model order. Empty when the record has none.
        internal static void Find(DFBlock block, int record, List<Door> doors)
        {
            doors.Clear();
            DFBlock.RmbSubRecord[] records = block.RmbBlock.SubRecords;
            if (records == null || record < 0 || record >= records.Length)
                return;
            DFBlock.RmbSubRecord rec = records[record];
            Vector3 recordPosition = new Vector3(rec.XPos, 0, BlocksFile.RMBDimension - rec.ZPos) * MeshReader.GlobalScale;
            Matrix4x4 recordMatrix = Matrix4x4.TRS(recordPosition, Quaternion.Euler(0, -rec.YRotation / BlocksFile.RotationDivisor, 0), Vector3.one);
            foreach (DFBlock.RmbBlock3dObjectRecord obj in rec.Exterior.Block3dObjectRecords)
            {
                ModelData model;
                if (!DaggerfallUnity.Instance.MeshReader.GetModelData(obj.ModelIdNum, out model) || model.Doors == null)
                    continue;
                Vector3 position = new Vector3(obj.XPos, -obj.YPos, obj.ZPos) * MeshReader.GlobalScale;
                Vector3 rotation = new Vector3(-obj.XRotation / BlocksFile.RotationDivisor, -obj.YRotation / BlocksFile.RotationDivisor, -obj.ZRotation / BlocksFile.RotationDivisor);
                Matrix4x4 matrix = recordMatrix * Matrix4x4.TRS(position, Quaternion.Euler(rotation), RMBLayout.GetModelScaleVector(obj));
                foreach (StaticDoor door in GameObjectHelper.GetStaticDoors(ref model, block.Index, record, matrix))
                    if (door.doorType == DoorTypes.Building)
                        doors.Add(new Door { position = matrix.MultiplyPoint3x4(door.centre), normal = matrix.MultiplyVector(door.normal).normalized });
            }
        }

        // The building record's origin, block-local, for a building with no door in its model data.
        internal static Vector3 Origin(DFBlock block, int record)
        {
            DFBlock.RmbSubRecord rec = block.RmbBlock.SubRecords[record];
            return new Vector3(rec.XPos, 0, BlocksFile.RMBDimension - rec.ZPos) * MeshReader.GlobalScale;
        }
    }
}
